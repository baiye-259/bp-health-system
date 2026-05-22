"""
高血压临床决策支持 API
========================
基于《中国高血压防治指南（2024年修订版）》和 hypertension_kb.json 知识库。

端点:
  POST /assess_risk     — 心血管风险评估与分层管理
  POST /drug_decision   — 降压药物推荐与禁忌筛查

医疗免责声明：本 API 仅用于辅助教学与临床参考，不可替代执业医师的个体化判断。
"""

from flask import Flask, request, jsonify
import json
import os
import math

app = Flask(__name__)

# ---------------------------------------------------------------------------
# 加载知识库
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(BASE_DIR, "hypertension_kb.json")

with open(KB_PATH, "r", encoding="utf-8") as f:
    kb = json.load(f)

MATRIX = kb["risk_assessment"]["matrix"]
MANAGEMENT = kb["risk_assessment"]["management"]
DRUG_CLASSES = kb["western_medication"]["drug_classes"]
DECISION_RULES = kb["western_medication"]["decision_rules"]
COMBINATION = kb["western_medication"]["combination_therapy"]

DISCLAIMER = (
    "⚠️ 医疗免责声明：本 API 提供的内容仅用于辅助教学与临床参考，"
    "不构成医疗建议。所有治疗决策必须由执业医师结合患者具体情况制定。"
    "开发者不承担因使用本 API 信息而导致的任何医疗责任。"
)

# ---------------------------------------------------------------------------
# 辅助函数 — 血压分级
# ---------------------------------------------------------------------------
def classify_bp(sbp, dbp):
    """根据 2024 中国指南对诊室血压进行分级。"""
    if sbp >= 180 or dbp >= 110:
        return "grade3"
    if sbp >= 160 or dbp >= 100:
        return "grade2"
    if sbp >= 140 or dbp >= 90:
        return "grade1"
    if sbp >= 130 or dbp >= 85:
        return "normal_high"
    if sbp >= 120 or dbp >= 80:
        return "normal"
    return "ideal"


BP_LABELS = {
    "ideal":       "理想血压 (<120/<80)",
    "normal":      "正常血压 (120-129/80-84)",
    "normal_high": "正常高值 (130-139/85-89)",
    "grade1":      "1级高血压 (140-159/90-99)",
    "grade2":      "2级高血压 (160-179/100-109)",
    "grade3":      "3级高血压 (≥180/≥110)",
}

# ---------------------------------------------------------------------------
# 辅助函数 — 危险因素计数
# ---------------------------------------------------------------------------
def count_risk_factors(data):
    """
    根据输入数据计数心血管危险因素（每项计 1 分）。
    返回 (count, details_list)。
    """
    count = 0
    details = []

    age = data.get("age")
    gender = data.get("gender", "male")
    if age is not None:
        threshold = 55 if gender == "male" else 65
        if age >= threshold:
            count += 1
            details.append(f"年龄（{age}岁, {gender} ≥ {threshold}岁）")

    if data.get("smoking"):
        count += 1
        details.append("吸烟")

    if data.get("dyslipidemia"):
        count += 1
        details.append("血脂异常（TC≥5.2 或 LDL-C≥3.4 或 HDL-C<1.0）")

    if data.get("impaired_glucose"):
        count += 1
        details.append("血糖异常（空腹 6.1-6.9 或 OGTT 2h 7.8-11.0）")

    bmi = data.get("bmi")
    obesity = data.get("obesity")
    waist = data.get("waist")
    if obesity or (bmi is not None and bmi >= 28):
        count += 1
        if bmi is not None:
            details.append(f"肥胖（BMI={bmi} ≥ 28）")
        else:
            details.append("肥胖（BMI ≥ 28 或腹围超标）")
    elif waist is not None:
        gender = data.get("gender", "male")
        limit = 90 if gender == "male" else 85
        if waist >= limit:
            count += 1
            details.append(f"中心性肥胖（腰围 {waist} ≥ {limit}cm）")

    if data.get("family_history"):
        count += 1
        details.append("早发 CVD 家族史（一级亲属 <55♂/<65♀）")

    hcy = data.get("hcy")
    if data.get("high_hcy") or (hcy is not None and hcy >= 15):
        count += 1
        if hcy is not None:
            details.append(f"高同型半胱氨酸血症（Hcy={hcy} ≥ 15 μmol/L，H型高血压）")
        else:
            details.append("高同型半胱氨酸血症（Hcy ≥ 15 μmol/L）")

    return count, details


# ---------------------------------------------------------------------------
# 辅助函数 — eGFR 估算（CKD-EPI 2021，简化版）
# ---------------------------------------------------------------------------
def estimate_egfr(scr, age, gender="male"):
    """
    使用 CKD-EPI 2021 公式估算 eGFR (ml/min/1.73m²)。
    scr: 血肌酐 (μmol/L)
    age: 年龄 (岁)
    gender: "male" 或 "female"
    返回 None 如果参数不足。
    """
    if scr is None or age is None:
        return None
    # 转换为 mg/dL
    scr_mg = scr / 88.4
    if gender == "female":
        k = 0.7
        alpha = -0.241
        multiplier = 1.012
    else:
        k = 0.9
        alpha = -0.302
        multiplier = 1.0

    if scr_mg <= k:
        egfr = 142 * (scr_mg / k) ** alpha * (0.9938 ** age) * multiplier
    else:
        egfr = 142 * (scr_mg / k) ** (-1.200) * (0.9938 ** age) * multiplier

    return round(egfr, 1)


# ---------------------------------------------------------------------------
# 辅助函数 — 风险等级归一化
# ---------------------------------------------------------------------------
RISK_LEVEL_MAP = {
    "低危":    "低危",
    "中危":    "中危",
    "中/高危": "高危",    # 矩阵边界值，从严归入高危管理
    "高危":    "高危",
    "极高位":  "极高位",
    "很高危":  "极高位",  # 别名
}


def normalize_risk_level(raw_level):
    """将矩阵中的原始风险等级归一化为管理层级可识别的 key。"""
    return RISK_LEVEL_MAP.get(raw_level, raw_level)


# ---------------------------------------------------------------------------
# 辅助函数 — 参数校验
# ---------------------------------------------------------------------------
def validate_bp_params(data):
    """校验血压相关必填参数，返回 (sbp, dbp, error_msg)。"""
    sbp = data.get("sbp")
    dbp = data.get("dbp")

    if sbp is None or dbp is None:
        return None, None, "缺少必填参数：sbp（收缩压）和 dbp（舒张压）均为必填项"

    if not isinstance(sbp, (int, float)) or not isinstance(dbp, (int, float)):
        return None, None, "参数类型错误：sbp 和 dbp 必须为数字"

    if sbp <= 0 or dbp <= 0 or sbp > 300 or dbp > 200:
        return None, None, f"血压值超出合理范围：sbp={sbp}, dbp={dbp}（请检查输入）"

    if dbp >= sbp:
        return None, None, f"舒张压({dbp})不能大于或等于收缩压({sbp})，请检查输入"

    return int(sbp), int(dbp), None


# ===================================================================
# 端点 1：心血管风险评估
# ===================================================================
@app.route("/assess_risk", methods=["POST"])
def assess_risk():
    """
    接收患者血压及危险因素，返回风险等级和管理建议。

    请求体示例：
    {
      "sbp": 150, "dbp": 95,
      "age": 55, "gender": "male",
      "smoking": true, "diabetes": false,
      "tod": false, "cvd": false, "ckd": false
    }

    额外可选字段：dyslipidemia, impaired_glucose, bmi, obesity, waist,
                  family_history, hcy, high_hcy
    """
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "请求体不是有效的 JSON 格式", "disclaimer": DISCLAIMER}), 400

    if data is None:
        return jsonify({"error": "请求体为空，请提供 JSON 数据", "disclaimer": DISCLAIMER}), 400

    # 校验血压
    sbp, dbp, err = validate_bp_params(data)
    if err:
        return jsonify({"error": err, "disclaimer": DISCLAIMER}), 400

    # ---------- 血压分级 ----------
    bp_grade = classify_bp(sbp, dbp)

    if bp_grade in ("ideal", "normal"):
        return jsonify({
            "bp_grade": bp_grade,
            "bp_label": BP_LABELS[bp_grade],
            "risk_level": "正常",
            "management": "无需特殊干预，保持健康生活方式。定期监测血压。",
            "risk_factors": [],
            "disclaimer": DISCLAIMER,
        })

    # ---------- 危险因素 ----------
    rf_count, rf_details = count_risk_factors(data)

    # ---------- 临床合并症 ----------
    has_cvd = data.get("cvd", False)
    has_ckd = data.get("ckd", False)
    has_diabetes = data.get("diabetes", False)
    has_clinical_disease = has_cvd or has_ckd or has_diabetes

    # ---------- 靶器官损害 ----------
    has_tod = data.get("tod", False)

    # ---------- 查询风险矩阵 ----------
    matrix_key = bp_grade  # normal_high / grade1 / grade2 / grade3
    row = MATRIX.get(matrix_key)
    if not row:
        return jsonify({"error": f"无法识别的血压分级：{bp_grade}", "disclaimer": DISCLAIMER}), 500

    if has_clinical_disease:
        risk_level = row["with_cvd_ckd_dm"]
    elif has_tod or rf_count >= 3:
        risk_level = row["ge3_rf_or_hmod"]
    elif rf_count >= 1:
        risk_level = row["1_2_rf"]
    else:
        risk_level = row["no_rf"]

    # ---------- 管理层级 ----------
    normalized_level = normalize_risk_level(risk_level)
    mgmt = MANAGEMENT.get(normalized_level, {})
    if not mgmt:
        return jsonify({"error": f"未知风险等级：{risk_level}", "disclaimer": DISCLAIMER}), 500

    # ---------- 构建返回 ----------
    return jsonify({
        "sbp": sbp,
        "dbp": dbp,
        "bp_grade": bp_grade,
        "bp_label": BP_LABELS[bp_grade],
        "risk_factor_count": rf_count,
        "risk_factors": rf_details,
        "target_organ_damage": has_tod,
        "clinical_disease": {
            "cvd": has_cvd,
            "ckd": has_ckd,
            "diabetes": has_diabetes,
        },
        "risk_level": risk_level,
        "management": mgmt.get("key_points", ""),
        "drug_start": mgmt.get("drug_start", ""),
        "bp_target": mgmt.get("bp_target", "<140/90 mmHg"),
        "follow_up": mgmt.get("follow_up", "遵医嘱"),
        "guideline_note": MANAGEMENT.get("guideline_note", ""),
        "disclaimer": DISCLAIMER,
    })


# ===================================================================
# 端点 2：药物决策
# ===================================================================
@app.route("/drug_decision", methods=["POST"])
def drug_decision():
    """
    接收患者临床特征，返回推荐药物方案和禁忌提示。

    请求体示例：
    {
      "sbp": 160, "dbp": 95,
      "scr": 110, "potassium": 4.5,
      "gout": true, "pregnancy": false,
      "bilateral_renal_artery_stenosis": false
    }

    额外可选字段：age, gender, asthma, bradycardia, av_block,
                  heart_failure, coronary_disease, proteinuria,
                  diabetes, obesity, stroke_history
    """
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "请求体不是有效的 JSON 格式", "disclaimer": DISCLAIMER}), 400

    if data is None:
        return jsonify({"error": "请求体为空，请提供 JSON 数据", "disclaimer": DISCLAIMER}), 400

    # 校验血压
    sbp, dbp, err = validate_bp_params(data)
    if err:
        return jsonify({"error": err, "disclaimer": DISCLAIMER}), 400

    # ---------- 提取关键参数 ----------
    scr = data.get("scr")                # 血肌酐 μmol/L
    potassium = data.get("potassium")    # 血钾 mmol/L
    age = data.get("age")
    gender = data.get("gender", "male")

    gout = data.get("gout", False)
    pregnancy = data.get("pregnancy", False)
    bilateral_ras = data.get("bilateral_renal_artery_stenosis", False)
    asthma = data.get("asthma", False)
    bradycardia = data.get("bradycardia", False)
    av_block = data.get("av_block", False)

    # ---------- eGFR ----------
    egfr = None
    if scr is not None and age is not None:
        egfr = estimate_egfr(scr, age, gender)

    # ---------- 禁忌筛查 ----------
    contraindicated = []   # 绝对禁忌
    cautions = []          # 需注意/慎用
    recommended = []       # 推荐药物
    warnings = []          # 警告信息

    # --- ACEI/ARB 禁忌检查 ---
    acei_arb_contraindicated = False
    if pregnancy:
        contraindicated.append("ACEI/ARB（妊娠期绝对禁忌，可致胎儿肾发育异常）")
        acei_arb_contraindicated = True
    if bilateral_ras:
        contraindicated.append("ACEI/ARB（双侧肾动脉狭窄，可致急性肾衰竭）")
        acei_arb_contraindicated = True
    if potassium is not None and potassium > 5.5:
        contraindicated.append(f"ACEI/ARB（高钾血症 K⁺={potassium} > 5.5 mmol/L）")
        acei_arb_contraindicated = True
    elif potassium is not None and potassium > 5.0:
        cautions.append(f"ACEI/ARB 需慎用并严密监测血钾（当前 K⁺={potassium} > 5.0）")
        acei_arb_contraindicated = True  # 保守做法

    # ACEI 特有禁忌
    acei_specific = False
    if data.get("angioedema_history"):
        contraindicated.append("ACEI（血管性水肿史，可换用 ARB 但需谨慎评估）")
        acei_specific = True

    # --- 利尿剂禁忌检查 ---
    thiazide_contraindicated = False
    if gout:
        contraindicated.append("噻嗪类利尿剂/氢氯噻嗪（痛风病史，可诱发急性发作）")
        thiazide_contraindicated = True
    if potassium is not None and potassium < 3.5:
        cautions.append(f"噻嗪类利尿剂需慎用（当前低钾 K⁺={potassium} < 3.5 mmol/L），应先纠正低钾")
        thiazide_contraindicated = True
    if egfr is not None and egfr < 30:
        contraindicated.append(f"噻嗪类利尿剂（eGFR={egfr} < 30，噻嗪类已无效，应换用袢利尿剂如呋塞米）")
        thiazide_contraindicated = True

    # MRA 禁忌
    if potassium is not None and potassium > 5.0:
        contraindicated.append("醛固酮拮抗剂/螺内酯（高钾血症风险）")
    if egfr is not None and egfr < 30:
        cautions.append(f"螺内酯需慎用（eGFR={egfr} < 30）")

    # --- β 受体阻滞剂禁忌 ---
    beta_blocker_contraindicated = False
    if asthma:
        contraindicated.append("β受体阻滞剂（哮喘病史，可诱发支气管痉挛，即使是β₁选择性也应慎用）")
        beta_blocker_contraindicated = True
    if av_block:
        contraindicated.append("β受体阻滞剂（房室传导阻滞，可加重传导障碍）")
        beta_blocker_contraindicated = True
    if bradycardia:
        contraindicated.append("β受体阻滞剂（心动过缓 HR<50，可进一步减慢心率）")
        beta_blocker_contraindicated = True

    # --- CCB 特别注意 ---
    # 非 DHP-CCB（维拉帕米/地尔硫䓬）与 β 阻滞剂联用禁忌
    if beta_blocker_contraindicated is False and (bradycardia or av_block):
        cautions.append("如需 CCB，应选用二氢吡啶类（氨氯地平/硝苯地平），避免非二氢吡啶类（维拉帕米/地尔硫䓬）")

    # ---------- 构建推荐方案 ----------
    bp_grade = classify_bp(sbp, dbp)
    need_immediate_drug = bp_grade in ("grade3",) or data.get("cvd") or data.get("ckd") or data.get("diabetes")

    # 强适应证检查
    has_cad = data.get("coronary_disease", False)
    has_hf = data.get("heart_failure", False)
    has_proteinuria = data.get("proteinuria", False)
    has_diabetes = data.get("diabetes", False)
    is_obese = data.get("obesity", False) or (data.get("bmi") is not None and data.get("bmi", 0) >= 28)

    # Step 1: 确定可用的药物类别
    available_classes = []

    # CCB (DHP)
    available_classes.append({
        "class": "CCB（二氢吡啶类）",
        "drug": "氨氯地平",
        "dose": "5mg qd",
        "note": "无绝对禁忌，一线降压，中国人群首选联合基础",
    })

    # ACEI/ARB
    if not acei_arb_contraindicated:
        if not acei_specific:
            available_classes.append({
                "class": "ACEI",
                "drug": "培哚普利",
                "dose": "4-8mg qd",
                "note": "优先推荐（靶器官保护、蛋白尿、糖尿病获益）",
            })
        else:
            available_classes.append({
                "class": "ARB",
                "drug": "缬沙坦",
                "dose": "80-160mg qd",
                "note": "ACEI 禁忌时替代（血管性水肿史）",
            })

    # 噻嗪类利尿剂
    if not thiazide_contraindicated:
        if is_obese or bp_grade in ("grade2", "grade3"):
            available_classes.append({
                "class": "利尿剂（噻嗪样）",
                "drug": "吲达帕胺",
                "dose": "1.5mg qd",
                "note": "肥胖/容量负荷型/难治性高血压优选",
            })

    # β 受体阻滞剂
    if not beta_blocker_contraindicated:
        if has_cad or has_hf:
            available_classes.append({
                "class": "β受体阻滞剂",
                "drug": "比索洛尔",
                "dose": "2.5-5mg qd",
                "note": "合并冠心病/心衰时强适应证",
            })

    # Step 2: 特殊人群优先
    if pregnancy:
        recommended.append({
            "class": "中枢 α₂ 激动剂",
            "drug": "甲基多巴",
            "dose": "250mg bid-tid",
            "note": "妊娠高血压一线首选",
        })
        if not beta_blocker_contraindicated:
            recommended.append({
                "class": "β受体阻滞剂",
                "drug": "拉贝洛尔",
                "dose": "100mg bid",
                "note": "妊娠高血压（兼具α+β阻滞），二线或联合",
            })
        recommended.append({
            "class": "CCB（二氢吡啶类）",
            "drug": "硝苯地平",
            "dose": "30mg qd（控释片）",
            "note": "妊娠高血压可用（缓释/控释剂型）",
        })
    elif has_cad or has_hf:
        # 冠心病/心衰：β 阻滞剂 + ACEI/ARB
        if not beta_blocker_contraindicated:
            recommended.append({
                "class": "β受体阻滞剂",
                "drug": "比索洛尔",
                "dose": "2.5-5mg qd",
                "note": "冠心病/心衰核心药物",
            })
        if not acei_arb_contraindicated:
            recommended.append({
                "class": "ACEI",
                "drug": "培哚普利",
                "dose": "4-8mg qd",
                "note": "冠心病/心衰核心药物，改善预后",
            })
        # 加 CCB 确保达标
        if len(recommended) < 2:
            recommended.append({
                "class": "CCB（二氢吡啶类）",
                "drug": "氨氯地平",
                "dose": "5mg qd",
                "note": "联合降压确保达标",
            })
    else:
        # 常规路径：A+C 首选联合
        # 推荐 CCB
        recommended.append({
            "class": "CCB（二氢吡啶类）",
            "drug": "氨氯地平",
            "dose": "5mg qd",
            "note": "一线降压药物，无绝对禁忌，中国高血压人群首选联合基础",
        })

        if not acei_arb_contraindicated:
            recommended.append({
                "class": "ACEI",
                "drug": "培哚普利",
                "dose": "4-8mg qd",
                "note": "RAAS阻断，与CCB联合（A+C方案），降压最强且代谢中性",
            })
        elif not thiazide_contraindicated:
            recommended.append({
                "class": "利尿剂（噻嗪样）",
                "drug": "吲达帕胺",
                "dose": "1.5mg qd",
                "note": "ACEI/ARB禁忌时的替代联合方案（C+D）",
            })
        else:
            warnings.append("ACEI/ARB 和噻嗪类利尿剂均存在禁忌，建议专科评估后制定个体化方案")

    # Step 3: 严重高血压 → 考虑三联
    if bp_grade == "grade3" and len(recommended) >= 2 and not thiazide_contraindicated and not pregnancy:
        recommended.append({
            "class": "利尿剂（噻嗪样）",
            "drug": "吲达帕胺",
            "dose": "1.5mg qd",
            "note": "3级高血压建议尽早三联联合（A+C+D）",
        })

    # ---------- 补充 eGFR 提示 ----------
    if egfr is not None:
        if egfr < 30:
            warnings.append(f"eGFR={egfr} < 30：噻嗪类利尿剂无效，容量管理应使用袢利尿剂（呋塞米/托拉塞米）；ACEI/ARB 需在严密监测下慎重使用")
        elif egfr < 60:
            warnings.append(f"eGFR={egfr} 30-59（CKD 3期）：使用 ACEI/ARB 后 1-2 周应复查血钾和肌酐")
        recommended.append({
            "class": "实验室",
            "drug": f"eGFR ≈ {egfr} ml/min/1.73m²",
            "dose": "CKD-EPI 2021 估算值",
            "note": "基于 Scr 和年龄的估算值，建议核验",
        })

    # ---------- 构建返回 ----------
    return jsonify({
        "sbp": sbp,
        "dbp": dbp,
        "bp_grade": bp_grade,
        "bp_label": BP_LABELS[bp_grade],
        "serum_creatinine": scr,
        "egfr_estimated": egfr,
        "potassium": potassium,
        "contraindicated": contraindicated if contraindicated else ["无绝对禁忌"],
        "cautions": cautions if cautions else [],
        "recommended": recommended,
        "combination_strategy": (
            "A+C（ACEI/ARB + CCB）为中国高血压人群首选联合方案"
            if not acei_arb_contraindicated
            else "C+D（CCB + 利尿剂）为备选联合方案"
        ),
        "warnings": warnings if warnings else [],
        "need_immediate_drug": need_immediate_drug,
        "note": "以上为知识库参考建议，需医生结合患者完整临床资料审核确认",
        "disclaimer": DISCLAIMER,
    })


# ===================================================================
# 健康检查 / 错误处理
# ===================================================================
@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "service": "高血压临床决策支持 API V3.0",
        "guideline": kb["guideline"],
        "endpoints": {
            "/assess_risk":  "POST — 心血管风险评估与分层管理",
            "/drug_decision": "POST — 降压药物推荐与禁忌筛查",
        },
        "disclaimer": DISCLAIMER,
    })


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "端点不存在。可用端点：POST /assess_risk, POST /drug_decision"}), 404


@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "不支持的 HTTP 方法。请使用 POST 请求。"}), 405


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "服务器内部错误，请稍后重试。", "disclaimer": DISCLAIMER}), 500


# ===================================================================
# 启动入口
# ===================================================================
if __name__ == "__main__":
    print("=" * 60)
    print("  高血压临床决策支持 API V3.0")
    print(f"  指南依据：{kb['guideline']}")
    print(f"  知识库版本：{kb['version']}")
    print("=" * 60)
    print(f"  端点：")
    print(f"    POST /assess_risk   — 风险评估")
    print(f"    POST /drug_decision — 药物决策")
    print("=" * 60)
    print(DISCLAIMER)
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=True)
