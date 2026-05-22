// 高血压知识库核心数据
// 基于《中国高血压防治指南（2024年修订版）》
// 精简自 hypertension_kb.json

module.exports = {
  version: '3.0',
  guideline: '中国高血压防治指南2024',

  // 血压分级
  bpClassification: [
    { grade: 'ideal',      label: '理想血压',        sbp: '<120',    dbp: '<80' },
    { grade: 'normal',     label: '正常血压',        sbp: '120-129', dbp: '80-84' },
    { grade: 'normal_high', label: '正常高值',        sbp: '130-139', dbp: '85-89' },
    { grade: 'grade1',     label: '1级高血压',       sbp: '140-159', dbp: '90-99' },
    { grade: 'grade2',     label: '2级高血压',       sbp: '160-179', dbp: '100-109' },
    { grade: 'grade3',     label: '3级高血压',       sbp: '≥180',    dbp: '≥110' }
  ],

  // 心血管危险因素
  riskFactors: [
    { id: 'age',        name: '年龄',         desc: '男≥55岁，女≥65岁' },
    { id: 'smoking',    name: '吸烟',         desc: '当前吸烟或戒烟不足1年' },
    { id: 'lipid',      name: '血脂异常',     desc: 'TC≥5.2或LDL-C≥3.4或HDL-C<1.0' },
    { id: 'glucose',    name: '血糖异常',     desc: '空腹血糖6.1-6.9或糖耐量异常' },
    { id: 'obesity',    name: '肥胖',         desc: 'BMI≥28或腹围男≥90女≥85cm' },
    { id: 'family',     name: '早发CVD家族史', desc: '一级亲属发病男<55女<65' },
    { id: 'hcy',        name: '高同型半胱氨酸血症', desc: 'Hcy≥15μmol/L（H型高血压）' }
  ],

  // 靶器官损害
  targetOrganDamage: [
    { id: 'lvh',        name: '左心室肥厚',     desc: '心电图/超声心动图证实' },
    { id: 'plaque',     name: '颈动脉斑块',     desc: 'IMT≥0.9mm或斑块≥1.5mm' },
    { id: 'pwv',        name: '动脉僵硬度增加', desc: 'baPWV≥18m/s或cfPWV>10m/s' },
    { id: 'microalb',   name: '微量白蛋白尿',   desc: 'UACR 30-300mg/g' },
    { id: 'ckd_mod',    name: '中度CKD',        desc: 'eGFR 30-59 ml/min/1.73m²' },
    { id: 'ckd_severe', name: '严重CKD',        desc: 'eGFR<30或UACR>300mg/g' },
    { id: 'retina',     name: '眼底病变',       desc: 'KW III-IV级' },
    { id: 'brain',      name: '脑影像异常',     desc: '腔隙性梗死/脑白质病变' }
  ],

  // 风险分层矩阵
  riskMatrix: {
    normal_high: { no_rf: '低危',    '1_2_rf': '低危',    ge3_rf_or_hmod: '中危',  with_cvd_ckd_dm: '极高位' },
    grade1:      { no_rf: '低危',    '1_2_rf': '中危',    ge3_rf_or_hmod: '高危',  with_cvd_ckd_dm: '极高位' },
    grade2:      { no_rf: '中危',    '1_2_rf': '高危',    ge3_rf_or_hmod: '极高位', with_cvd_ckd_dm: '极高位' },
    grade3:      { no_rf: '高危',    '1_2_rf': '极高位',  ge3_rf_or_hmod: '极高位', with_cvd_ckd_dm: '极高位' }
  },

  // 管理层级
  management: {
    '低危': {
      drugStart: '生活方式干预3-6个月，不达标→启动药物治疗',
      bpTarget: '<140/90 mmHg',
      followUp: '每3-6个月',
      keyPoints: '健康教育为主、家庭自测血压'
    },
    '中危': {
      drugStart: '生活方式干预1-3个月，不达标→启动药物治疗',
      bpTarget: '<140/90 mmHg（可考虑<130/80）',
      followUp: '每1-3个月',
      keyPoints: '严格生活方式管理+定期评估'
    },
    '高危': {
      drugStart: '立即启动药物治疗+生活方式干预',
      bpTarget: '<130/80 mmHg（如可耐受）',
      followUp: '每月至少1次',
      keyPoints: '每月随访，滴定药物剂量'
    },
    '极高位': {
      drugStart: '立即启动药物治疗+强化生活方式干预',
      bpTarget: '<130/80 mmHg（尽早达标，4周内）',
      followUp: '每1-2周',
      keyPoints: '强化联合治疗，筛查并管理所有危险因素'
    }
  },

  // 药物分类
  drugClasses: [
    {
      class: 'ACEI',
      name: '血管紧张素转化酶抑制剂',
      drug: '培哚普利',
      dose: '4-8mg qd',
      otherDrugs: ['依那普利', '雷米普利', '贝那普利'],
      mechanism: '抑制ACE→AngⅡ↓、缓激肽↑→血管舒张',
      contraindications: ['双侧肾动脉狭窄', '妊娠', '血钾>5.5mmol/L', '血管性水肿史'],
      adverse: '干咳(10-20%)、高钾血症、血管性水肿'
    },
    {
      class: 'ARB',
      name: '血管紧张素Ⅱ受体拮抗剂',
      drug: '缬沙坦',
      dose: '80-160mg qd',
      otherDrugs: ['厄贝沙坦', '替米沙坦', '氯沙坦'],
      mechanism: '阻断AT₁受体→血管舒张、醛固酮↓',
      contraindications: ['双侧肾动脉狭窄', '妊娠', '血钾>5.5mmol/L'],
      adverse: '高钾血症、肌酐升高（发生率低于ACEI）'
    },
    {
      class: 'CCB',
      name: '钙通道阻滞剂（二氢吡啶类）',
      drug: '氨氯地平',
      dose: '5-10mg qd',
      otherDrugs: ['硝苯地平控释片', '非洛地平'],
      mechanism: '阻断血管平滑肌L型钙通道→血管扩张',
      contraindications: [],
      adverse: '头痛、面部潮红、踝部水肿'
    },
    {
      class: 'Diuretic',
      name: '噻嗪类利尿剂',
      drug: '氢氯噻嗪',
      dose: '12.5-25mg qd',
      otherDrugs: ['吲达帕胺', '氯噻酮'],
      mechanism: '抑制远曲小管Na⁺-Cl⁻共转运体→排钠利尿',
      contraindications: ['痛风', '血钾<3.5mmol/L', 'eGFR<30'],
      adverse: '低钾/低钠、高尿酸血症、糖脂代谢异常'
    },
    {
      class: 'BB',
      name: 'β受体阻滞剂',
      drug: '美托洛尔',
      dose: '25-100mg bid',
      otherDrugs: ['比索洛尔', '卡维地洛'],
      mechanism: '阻断β₁受体→心率↓、心输出量↓、肾素↓',
      contraindications: ['二度及以上AVB', '严重心动过缓(HR<50)', '哮喘急性发作'],
      adverse: '心动过缓、支气管痉挛、疲劳、代谢异常'
    }
  ],

  // 用药决策规则
  decisionRules: [
    { condition: '痛风', action: '禁用噻嗪类利尿剂（氢氯噻嗪等）', class: 'Diuretic', type: 'contraindicate' },
    { condition: '血钾>5.5', action: '禁用ACEI/ARB', class: 'ACEI/ARB', type: 'contraindicate' },
    { condition: '双侧肾动脉狭窄', action: '禁用ACEI/ARB', class: 'ACEI/ARB', type: 'contraindicate' },
    { condition: '妊娠', action: '禁用ACEI/ARB，推荐甲基多巴/拉贝洛尔', class: 'ACEI/ARB', type: 'contraindicate' },
    { condition: '哮喘', action: '禁用β受体阻滞剂', class: 'BB', type: 'contraindicate' },
    { condition: '血钾<3.5', action: '慎用噻嗪类利尿剂，先纠正低钾', class: 'Diuretic', type: 'caution' },
    { condition: 'eGFR<30', action: '噻嗪类无效，换用袢利尿剂（呋塞米）', class: 'Diuretic', type: 'switch' },
    { condition: '糖尿病或蛋白尿', action: '优先ACEI/ARB', class: 'ACEI/ARB', type: 'prefer' },
    { condition: '冠心病或心衰', action: '优先β受体阻滞剂+ACEI/ARB', class: 'BB+ACEI/ARB', type: 'prefer' },
    { condition: '无禁忌', action: '推荐A+C方案（氨氯地平+培哚普利）', class: 'CCB+ACEI', type: 'recommend' }
  ],

  // 联合方案
  combinations: [
    { code: 'A+C', drugs: 'ACEI/ARB + CCB', feature: '降压最强，代谢中性，中国高血压人群首选' },
    { code: 'A+D', drugs: 'ACEI/ARB + 利尿剂', feature: 'RAAS+容量双重阻断，盐敏感性优选' },
    { code: 'C+D', drugs: 'CCB + 利尿剂', feature: '二线联合方案' },
    { code: 'A+C+D', drugs: 'ACEI/ARB + CCB + 利尿剂', feature: '难治性高血压基础三联方案' }
  ],

  // 非药物治疗
  nonPharmacological: [
    { name: '限盐', target: '<5g食盐/天', reduction: '5-6 mmHg' },
    { name: '减重', target: 'BMI<24，腰围男<90女<85cm', reduction: '~1 mmHg/kg' },
    { name: '规律运动', target: '≥150分钟/周中等强度有氧', reduction: '4-9 mmHg' },
    { name: 'DASH饮食', target: '富含蔬果、低脂乳制品、全谷物', reduction: '8-14 mmHg' },
    { name: '限酒', target: '男<25g/天，女<15g/天', reduction: '3-4 mmHg' },
    { name: '戒烟', target: '完全戒烟', reduction: '降低总体CVD风险' },
    { name: '补钾', target: '3500-5000 mg/天（肾功能正常者）', reduction: '3-5 mmHg' }
  ],

  // 中医辨证
  tcmSyndromes: [
    {
      name: '肝阳上亢',
      symptoms: '眩晕耳鸣，头痛且胀，急躁易怒，面红目赤',
      formula: '天麻钩藤饮加减',
      acupuncture: ['太冲', '风池', '百会', '侠溪', '太溪', '行间'],
      method: '太冲泻法、风池平补平泻、太溪补法'
    },
    {
      name: '痰湿内阻',
      symptoms: '头重如裹，胸闷恶心，肢体困重，形体肥胖',
      formula: '半夏白术天麻汤合泽泻汤加减',
      acupuncture: ['丰隆', '中脘', '足三里', '脾俞', '阴陵泉', '内关'],
      method: '丰隆泻法、足三里补法（可温针灸）'
    },
    {
      name: '肝肾阴虚',
      symptoms: '眩晕日久，腰膝酸软，耳鸣如蝉，五心烦热',
      formula: '杞菊地黄汤合镇肝熄风汤加减',
      acupuncture: ['太溪', '三阴交', '肾俞', '肝俞', '百会', '涌泉'],
      method: '补法为主，肾俞可温和灸'
    }
  ],

  // 锻炼动作
  exercises: [
    {
      name: '靠墙静蹲',
      steps: '背靠墙，下滑至膝90°-120°，保持呼吸不憋气，3-4组/次',
      benefit: '等长运动降压效果最优，SBP降幅8-10mmHg',
      caution: '膝关节痛者停止，血压≥180/110未控者禁忌'
    },
    {
      name: '八段锦',
      steps: '每日1遍（15-18分钟），每周5-7天，八式完整练习',
      benefit: 'SBP下降5-7mmHg，DBP下降3-4mmHg',
      caution: '动作配合呼吸，循序渐进'
    },
    {
      name: '降压呼吸训练',
      steps: '鼻吸4秒→口呼6秒，<10次/分，10-15分钟/日',
      benefit: 'SBP降幅8-10mmHg，激活副交感神经',
      caution: '头晕时改为自然呼吸'
    }
  ],

  // 常见问答
  faq: [
    { q: '血压正常了可以停药吗？', a: '不可以擅自停药。血压正常是药物作用下的结果，停药后血压通常会在数天至数周内反弹。应在医生指导下减量，不直接停药。' },
    { q: '夏天血压偏低怎么办？', a: '夏季血管扩张，血压可自然下降5-10mmHg。连续3天偏低可联系医生调整剂量，切勿自行停药。' },
    { q: '降压药什么时候吃最好？', a: 'TIME研究（2022，Lancet）证实早服和晚服对心血管结局无显著差异。最重要的是每天固定在同一时间服用。' },
    { q: '降压药伤肝肾吗？', a: '这是最常见的误区。高血压本身才是损伤肾的元凶。ACEI/ARB有明确肾脏保护作用。定期复查是安全监测，非"药物有毒"。' },
    { q: '中药能代替西药吗？', a: '不能完全替代。1级低危可尝试中医+生活方式3个月；2-3级高血压西药是基石，中药辅助改善症状。' }
  ],

  // 722血压测量原则
  bp722: {
    rule7: '连续测量7天（初诊/调药期），稳定后每周1-2天',
    rule2_1: '每天2个时段：早晨（起床后1h内、排尿后、服药前）+ 晚上（睡前1h）',
    rule2_2: '每时段测2次，间隔1-2分钟，取平均值记录'
  }
}
