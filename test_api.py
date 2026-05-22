"""
高血压临床决策支持 API 测试套件
=================================
使用 pytest + requests 测试 /assess_risk 和 /drug_decision 端点。

运行方式：
  1. 先启动 API 服务：python api.py
  2. 再运行测试：     pytest test_api.py -v

或使用 Flask 测试客户端（无需启动服务）：
  pytest test_api.py -v --test-client

测试覆盖：
  - 风险评估：不同血压等级 × 危险因素组合 × 合并症
  - 药物决策：不同禁忌场景下的推荐/禁用逻辑
  - 错误处理：缺少参数、无效值、边界条件
"""

import json
import os
import sys
import threading
import time

import pytest
import requests

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:5000")
RISK_URL = f"{BASE_URL}/assess_risk"
DRUG_URL = f"{BASE_URL}/drug_decision"

DISCLAIMER_KEY = "disclaimer"

# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def post_json(url, data, expected_status=200):
    """发送 POST 请求并返回 JSON，附带状态码断言。"""
    resp = requests.post(url, json=data, timeout=10)
    assert resp.status_code == expected_status, (
        f"期望 HTTP {expected_status}，实际 {resp.status_code}。"
        f"响应体: {resp.text[:500]}"
    )
    return resp.json()


# ---------------------------------------------------------------------------
# 模块级 Fixture：启动/关闭 Flask 服务
# ---------------------------------------------------------------------------
_server_thread = None


@pytest.fixture(scope="module")
def server():
    """在模块级别启动 Flask 开发服务器，所有测试结束后关闭。"""
    global _server_thread
    from api import app

    def run_server():
        app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

    _server_thread = threading.Thread(target=run_server, daemon=True)
    _server_thread.start()
    time.sleep(1.5)  # 等待服务就绪
    # 检查服务是否启动成功
    for _ in range(10):
        try:
            requests.get(BASE_URL, timeout=2)
            break
        except requests.ConnectionError:
            time.sleep(0.5)
    yield
    # teardown 由 daemon 线程自动结束


# ===================================================================
# 一、风险评估测试
# ===================================================================
class TestRiskAssessment:
    """POST /assess_risk 风险评估端点测试"""

    def test_grade1_zero_rf_returns_low_risk(self, server):
        """1级高血压 + 0危险因素 → 低危"""
        data = {
            "sbp": 150, "dbp": 95,
            "age": 40,           # <55，不算 RF
            "smoking": False,
            "diabetes": False,
            "tod": False,
            "cvd": False,
            "ckd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "grade1", f"血压分级应为 grade1，实际: {resp['bp_grade']}"
        assert resp["risk_factor_count"] == 0, f"RF 计数应为 0，实际: {resp['risk_factor_count']}"
        assert resp["risk_level"] == "低危", f"风险等级应为 '低危'，实际: {resp['risk_level']}"
        assert "management" in resp
        assert len(resp["risk_level"]) > 0
        assert DISCLAIMER_KEY in resp

    def test_grade2_smoking_returns_high_risk(self, server):
        """2级高血压 + 吸烟（1 RF） → 高危"""
        data = {
            "sbp": 165, "dbp": 105,
            "age": 50,           # <55，不算 RF
            "smoking": True,
            "diabetes": False,
            "tod": False,
            "cvd": False,
            "ckd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "grade2", f"血压分级应为 grade2，实际: {resp['bp_grade']}"
        assert resp["risk_factor_count"] == 1
        assert "吸烟" in str(resp["risk_factors"])
        # grade2 + 1-2 RF = 高危
        assert resp["risk_level"] == "高危", (
            f"2级高血压+1个RF应返回'高危'，实际: {resp['risk_level']}"
        )

    def test_grade1_with_cvd_returns_very_high_risk(self, server):
        """1级高血压 + 已确诊冠心病 → 很高危（极高位）"""
        data = {
            "sbp": 150, "dbp": 95,
            "age": 60,
            "smoking": False,
            "diabetes": False,
            "tod": False,
            "cvd": True,         # 已确诊冠心病
            "ckd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "grade1"
        assert resp["clinical_disease"]["cvd"] is True
        assert resp["risk_level"] == "极高位", (
            f"1级高血压+CVD应返回'极高位'（很高危），实际: {resp['risk_level']}"
        )
        assert "立即" in resp["drug_start"]

    def test_normal_high_with_3rf_returns_moderate_high_risk(self, server):
        """正常高值 + 3个危险因素 → 中/高危"""
        data = {
            "sbp": 135, "dbp": 88,
            "age": 56,           # RF1: 年龄 ≥55
            "gender": "male",
            "smoking": True,     # RF2
            "dyslipidemia": True, # RF3
            "diabetes": False,
            "tod": False,
            "cvd": False,
            "ckd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "normal_high", f"血压分级应为 normal_high，实际: {resp['bp_grade']}"
        assert resp["risk_factor_count"] >= 3, f"RF 计数应 ≥3，实际: {resp['risk_factor_count']}"
        # normal_high + ≥3 RF or HMOD = 中/高危
        assert resp["risk_level"] in ("中危", "高危", "中/高危"), (
            f"正常高值+≥3RF应返回'中危'或'高危'，实际: {resp['risk_level']}"
        )

    def test_missing_bp_returns_error(self, server):
        """缺少血压参数 → 应返回 400 和错误提示"""
        data = {
            "age": 55,
            "smoking": True,
        }
        resp = requests.post(RISK_URL, json=data, timeout=10)
        assert resp.status_code == 400, f"期望 400，实际: {resp.status_code}"
        body = resp.json()
        assert "error" in body
        assert "sbp" in body["error"] or "dbp" in body["error"] or "缺少" in body["error"]

    def test_invalid_sbp_dbp_returns_error(self, server):
        """舒张压大于收缩压 → 应返回错误"""
        data = {
            "sbp": 90, "dbp": 140,
        }
        resp = requests.post(RISK_URL, json=data, timeout=10)
        assert resp.status_code == 400
        body = resp.json()
        assert "error" in body

    def test_grade3_without_rf_returns_high_risk(self, server):
        """3级高血压 + 0危险因素 → 高危（基线即为高危）"""
        data = {
            "sbp": 185, "dbp": 115,
            "age": 40,
            "smoking": False,
            "diabetes": False,
            "tod": False,
            "cvd": False,
            "ckd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "grade3"
        assert resp["risk_level"] == "高危", (
            f"3级高血压+0RF应返回'高危'，实际: {resp['risk_level']}"
        )

    def test_normal_bp_returns_normal(self, server):
        """正常血压 → 返回'正常'，无需干预"""
        data = {
            "sbp": 118, "dbp": 78,
            "age": 30,
            "smoking": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] in ("ideal", "normal")
        assert resp["risk_level"] == "正常"

    def test_every_response_includes_disclaimer(self, server):
        """每个响应都必须包含医疗免责声明"""
        for payload in [
            {"sbp": 150, "dbp": 95},
            {"sbp": 120, "dbp": 80},
        ]:
            resp = post_json(RISK_URL, payload)
            assert DISCLAIMER_KEY in resp, f"响应缺少 disclaimer: {resp.keys()}"


# ===================================================================
# 二、药物决策测试
# ===================================================================
class TestDrugDecision:
    """POST /drug_decision 药物决策端点测试"""

    def test_no_contraindications_recommends_amlodipine_perindopril(self, server):
        """无禁忌 → 推荐氨氯地平 + 培哚普利（A+C方案）"""
        data = {
            "sbp": 155, "dbp": 95,
            "scr": 80,
            "potassium": 4.2,
            "age": 45,
            "gout": False,
            "pregnancy": False,
            "bilateral_renal_artery_stenosis": False,
            "asthma": False,
        }
        resp = post_json(DRUG_URL, data)

        # 验证推荐包含 CCB + ACEI
        drugs = [r["drug"] for r in resp["recommended"] if r["class"].startswith(("CCB", "ACEI", "ARB"))]
        assert "氨氯地平" in drugs, f"应推荐氨氯地平，实际推荐: {drugs}"
        has_acei_or_arb = "培哚普利" in drugs or "缬沙坦" in drugs
        assert has_acei_or_arb, f"应推荐 ACEI/ARB（培哚普利/缬沙坦），实际推荐: {drugs}"
        assert "A+C" in resp.get("combination_strategy", ""), (
            f"联合策略应为 A+C，实际: {resp.get('combination_strategy')}"
        )

    def test_gout_contraindicates_thiazide(self, server):
        """痛风病史 → 禁忌氢氯噻嗪（噻嗪类利尿剂）"""
        data = {
            "sbp": 160, "dbp": 95,
            "scr": 85,
            "potassium": 4.0,
            "age": 50,
            "gout": True,
            "pregnancy": False,
            "bilateral_renal_artery_stenosis": False,
            "asthma": False,
        }
        resp = post_json(DRUG_URL, data)

        # 禁用的应包含噻嗪类/氢氯噻嗪
        contra_text = " ".join(resp["contraindicated"])
        assert ("噻嗪" in contra_text or "氢氯噻嗪" in contra_text or "痛风" in contra_text), (
            f"禁忌列表中应包含噻嗪类利尿剂（痛风），实际: {resp['contraindicated']}"
        )
        # 推荐方案中不应出现利尿剂
        recommended_classes = [r["class"] for r in resp["recommended"]]
        has_thiazide = any("利尿剂" in c or "噻嗪" in c for c in recommended_classes)
        assert not has_thiazide, f"痛风患者推荐方案中不应含噻嗪类利尿剂，实际: {recommended_classes}"

    def test_high_k_plus_ras_disables_acei_arb(self, server):
        """高血钾 + 双侧肾动脉狭窄 → 禁用 ACEI/ARB"""
        data = {
            "sbp": 170, "dbp": 100,
            "scr": 120,
            "potassium": 5.7,    # >5.5 → 高钾
            "age": 60,
            "gout": False,
            "pregnancy": False,
            "bilateral_renal_artery_stenosis": True,
            "asthma": False,
        }
        resp = post_json(DRUG_URL, data)

        contra_text = " ".join(resp["contraindicated"])
        assert "ACEI" in contra_text or "ARB" in contra_text, (
            f"高钾+双侧RAS应禁用ACEI/ARB，实际禁忌: {resp['contraindicated']}"
        )
        # 推荐方案中不应出现 ACEI/ARB
        recommended_classes = [r["class"] for r in resp["recommended"]]
        has_raasi = any("ACEI" in c or "ARB" in c for c in recommended_classes)
        assert not has_raasi, f"高钾+RAS患者推荐方案中不应含 ACEI/ARB，实际: {recommended_classes}"
        # 应回退到 C+D 方案
        assert "C+D" in resp.get("combination_strategy", ""), (
            f"ACEI/ARB禁忌时应推荐C+D方案，实际策略: {resp.get('combination_strategy')}"
        )

    def test_pregnancy_recommends_methyldopa(self, server):
        """妊娠 → 推荐甲基多巴，禁用 ACEI/ARB"""
        data = {
            "sbp": 150, "dbp": 95,
            "scr": 55,
            "potassium": 4.0,
            "age": 30,
            "gender": "female",
            "gout": False,
            "pregnancy": True,
            "bilateral_renal_artery_stenosis": False,
            "asthma": False,
        }
        resp = post_json(DRUG_URL, data)

        # 禁忌必须包含 ACEI/ARB
        contra_text = " ".join(resp["contraindicated"])
        assert ("ACEI" in contra_text or "ARB" in contra_text), (
            f"妊娠应禁用ACEI/ARB，实际禁忌: {resp['contraindicated']}"
        )
        # 推荐必须包含甲基多巴
        drugs = [r["drug"] for r in resp["recommended"] if r["class"] != "实验室"]
        assert "甲基多巴" in drugs, (
            f"妊娠高血压应推荐甲基多巴作为一线药物，实际推荐: {drugs}"
        )
        # 推荐中可包含拉贝洛尔或硝苯地平
        pregnancy_drugs = [d for d in drugs if d in ("甲基多巴", "拉贝洛尔", "硝苯地平")]
        assert len(pregnancy_drugs) >= 2, f"妊娠应至少推荐2种安全药物，实际: {drugs}"

    def test_asthma_low_k_disables_beta_blocker_cautions_thiazide(self, server):
        """哮喘 + 低血钾 → 禁用 β 受体阻滞剂，慎用利尿剂"""
        data = {
            "sbp": 155, "dbp": 98,
            "scr": 90,
            "potassium": 3.2,    # 低钾
            "age": 40,
            "gout": False,
            "pregnancy": False,
            "bilateral_renal_artery_stenosis": False,
            "asthma": True,
        }
        resp = post_json(DRUG_URL, data)

        # 禁忌必须包含 β 受体阻滞剂
        contra_text = " ".join(resp["contraindicated"])
        assert "β受体" in contra_text or "β阻滞" in contra_text or "beta" in contra_text.lower(), (
            f"哮喘应禁用β受体阻滞剂，实际禁忌: {resp['contraindicated']}"
        )
        # 慎用或禁忌中应涉及利尿剂（低钾）
        cautions_text = " ".join(resp.get("cautions", []))
        all_text = contra_text + " " + cautions_text
        assert "利尿剂" in all_text or "噻嗪" in all_text or "钾" in all_text, (
            f"低钾应提示利尿剂慎用/禁忌，实际禁忌: {resp['contraindicated']}, 慎用: {resp.get('cautions', [])}"
        )
        # 推荐中不应含 β 阻滞剂
        recommended_classes = [r["class"] for r in resp["recommended"]]
        has_beta = any("β" in c for c in recommended_classes)
        assert not has_beta, f"哮喘患者推荐方案中不应含β受体阻滞剂，实际: {recommended_classes}"
        # 应包含 CCB
        drugs = [r["drug"] for r in resp["recommended"] if r["class"] != "实验室"]
        assert "氨氯地平" in drugs, f"应至少推荐CCB，实际: {drugs}"

    def test_empty_body_returns_error(self, server):
        """空请求体 → 400"""
        resp = requests.post(DRUG_URL, data="", headers={"Content-Type": "application/json"}, timeout=10)
        assert resp.status_code in (400, 415)

    def test_missing_bp_in_drug_decision(self, server):
        """药物决策缺少血压参数 → 400"""
        data = {"gout": True}
        resp = requests.post(DRUG_URL, json=data, timeout=10)
        assert resp.status_code == 400
        body = resp.json()
        assert "error" in body

    def test_ckd_stage4_egfr_below_30_warns_thiazide_ineffective(self, server):
        """eGFR < 30 → 提示噻嗪类无效"""
        data = {
            "sbp": 160, "dbp": 95,
            "scr": 350,          # 高肌酐 → eGFR 很低
            "potassium": 4.2,
            "age": 65,
            "gout": False,
            "pregnancy": False,
            "bilateral_renal_artery_stenosis": False,
            "asthma": False,
        }
        resp = post_json(DRUG_URL, data)

        # eGFR 应被计算且 <30
        egfr = resp.get("egfr_estimated")
        assert egfr is not None, "缺少 eGFR 估算值"
        assert egfr < 30, f"Scr=350+age=65 时 eGFR 应 <30，实际: {egfr}"

        # 禁忌或警告中应提示噻嗪类无效
        warnings_text = " ".join(resp.get("warnings", []))
        contra_text = " ".join(resp["contraindicated"])
        all_text = warnings_text + " " + contra_text
        assert "噻嗪" in all_text or "袢利尿剂" in all_text, (
            f"eGFR<30时应提示噻嗪无效需换袢利尿剂，实际警告: {resp.get('warnings')}, 禁忌: {resp['contraindicated']}"
        )

    def test_every_drug_response_includes_disclaimer(self, server):
        """每个药物决策响应都必须包含免责声明"""
        data = {
            "sbp": 150, "dbp": 95,
        }
        resp = post_json(DRUG_URL, data)
        assert DISCLAIMER_KEY in resp

    def test_invalid_json_returns_error(self, server):
        """无效 JSON 格式 → 400"""
        resp = requests.post(
            DRUG_URL,
            data="this is not json",
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        assert resp.status_code in (400, 415)


# ===================================================================
# 三、边界条件与集成测试
# ===================================================================
class TestEdgeCases:
    """边界条件和集成场景"""

    def test_extremely_high_bp_grade3_very_high_risk(self, server):
        """SBP 220 + CKD → 极高危，立即干预"""
        data = {
            "sbp": 220, "dbp": 130,
            "age": 70,
            "smoking": True,
            "diabetes": False,
            "tod": True,
            "cvd": False,
            "ckd": True,
        }
        resp = post_json(RISK_URL, data)

        assert resp["bp_grade"] == "grade3"
        assert resp["risk_level"] == "极高位"
        assert "立即" in resp["drug_start"]

    def test_elderly_female_risk_factor_counting(self, server):
        """老年女性（≥65）年龄应计为危险因素"""
        data = {
            "sbp": 145, "dbp": 92,
            "age": 68,
            "gender": "female",
            "smoking": False,
            "diabetes": False,
            "tod": False,
            "cvd": False,
        }
        resp = post_json(RISK_URL, data)

        assert resp["risk_factor_count"] >= 1, (
            f"68岁女性应有年龄RF，实际计数: {resp['risk_factor_count']}"
        )

    def test_male_under_55_not_counted_as_rf(self, server):
        """年轻男性（<55）年龄不应计为危险因素"""
        data = {
            "sbp": 140, "dbp": 90,
            "age": 45,
            "gender": "male",
            "smoking": False,
            "diabetes": False,
            "tod": False,
            "cvd": False,
        }
        resp = post_json(RISK_URL, data)
        assert resp["risk_factor_count"] == 0

    def test_systolic_equal_diastolic_returns_error(self, server):
        """收缩压 = 舒张压 → 不合理，应报错"""
        data = {"sbp": 120, "dbp": 120}
        resp = requests.post(RISK_URL, json=data, timeout=10)
        assert resp.status_code == 400

    def test_root_endpoint_returns_service_info(self, server):
        """GET / 返回服务信息"""
        resp = requests.get(BASE_URL, timeout=10)
        assert resp.status_code == 200
        body = resp.json()
        assert "service" in body
        assert "endpoints" in body

    def test_404_endpoint(self, server):
        """不存在的端点返回 404"""
        resp = requests.get(f"{BASE_URL}/nonexistent", timeout=10)
        assert resp.status_code == 404


# ===================================================================
# 直接运行（无需启动外部服务）
# ===================================================================
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
