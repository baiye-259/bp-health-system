// 高血压临床决策支持逻辑
// 风险评估 + 药物决策
// 端口自 api.py，适配微信小程序

const kb = require('./kb')

// 免责声明
const DISCLAIMER = '本结果仅用于辅助健康管理参考，不构成医疗建议。所有治疗决策必须由执业医师制定。'

/**
 * 根据 SBP/DBP 确定血压分级
 */
function classifyBp(sbp, dbp) {
  if (sbp >= 180 || dbp >= 110) return 'grade3'
  if (sbp >= 160 || dbp >= 100) return 'grade2'
  if (sbp >= 140 || dbp >= 90)  return 'grade1'
  if (sbp >= 130 || dbp >= 85)  return 'normal_high'
  if (sbp >= 120 || dbp >= 80)  return 'normal'
  return 'ideal'
}

/**
 * 获取血压分级的标签
 */
function getBpLabel(grade) {
  const found = kb.bpClassification.find(c => c.grade === grade)
  return found ? found.label : grade
}

/**
 * 计数心血管危险因素
 * @param {Object} params - 患者参数
 * @returns {{count: number, items: string[]}}
 */
function countRiskFactors(params) {
  const items = []
  let count = 0

  const age = params.age
  const gender = params.gender || 'male'
  if (age !== undefined && age !== null) {
    const threshold = gender === 'male' ? 55 : 65
    if (age >= threshold) {
      count++
      items.push(`年龄(${age}岁,${gender}≥${threshold})`)
    }
  }

  if (params.smoking) {
    count++
    items.push('吸烟')
  }

  if (params.dyslipidemia) {
    count++
    items.push('血脂异常')
  }

  if (params.impairedGlucose) {
    count++
    items.push('血糖异常')
  }

  const bmi = params.bmi
  if (params.obesity || (bmi !== undefined && bmi !== null && bmi >= 28)) {
    count++
    items.push(bmi ? `肥胖(BMI=${bmi}≥28)` : '肥胖')
  }

  if (params.familyHistory) {
    count++
    items.push('早发CVD家族史')
  }

  if (params.highHcy || (params.hcy !== undefined && params.hcy !== null && params.hcy >= 15)) {
    count++
    items.push('高同型半胱氨酸血症')
  }

  return { count, items }
}

/**
 * 心血管风险评估
 * @param {Object} params - {sbp, dbp, age, gender, smoking, diabetes, cvd, ckd, tod, ...}
 * @returns {Object} 风险评估结果
 */
function assessRisk(params) {
  const { sbp, dbp } = params
  const grade = classifyBp(sbp, dbp)
  const bpLabel = getBpLabel(grade)

  if (grade === 'ideal' || grade === 'normal') {
    return {
      bpGrade: grade,
      bpLabel,
      bpValue: `${sbp}/${dbp}`,
      riskLevel: '正常',
      riskColor: 'success',
      management: '无需特殊干预，保持健康生活方式。定期监测血压。',
      riskFactors: [],
      disclaimer: DISCLAIMER
    }
  }

  // 计危险因素
  const { count: rfCount, items: rfItems } = countRiskFactors(params)

  // 临床合并症
  const hasCvd = params.cvd || false
  const hasCkd = params.ckd || false
  const hasDiabetes = params.diabetes || false
  const hasClinicalDisease = hasCvd || hasCkd || hasDiabetes

  // 靶器官损害
  const hasTod = params.tod || false

  // 查风险矩阵
  const matrixRow = kb.riskMatrix[grade]
  let riskLevel

  if (hasClinicalDisease) {
    riskLevel = matrixRow.with_cvd_ckd_dm
  } else if (hasTod || rfCount >= 3) {
    riskLevel = matrixRow.ge3_rf_or_hmod
  } else if (rfCount >= 1) {
    riskLevel = matrixRow['1_2_rf']
  } else {
    riskLevel = matrixRow.no_rf
  }

  // 管理层级
  const mgmt = kb.management[riskLevel] || kb.management['低危']

  // 风险等级颜色
  const riskColorMap = {
    '低危': 'success',
    '中危': 'warning',
    '高危': 'warning',
    '极高位': 'danger'
  }

  return {
    bpGrade: grade,
    bpLabel,
    bpValue: `${sbp}/${dbp}`,
    riskFactorCount: rfCount,
    riskFactors: rfItems,
    hasTargetOrganDamage: hasTod,
    clinicalDisease: { cvd: hasCvd, ckd: hasCkd, diabetes: hasDiabetes },
    riskLevel,
    riskColor: riskColorMap[riskLevel] || 'primary',
    management: mgmt.keyPoints,
    drugStart: mgmt.drugStart,
    bpTarget: mgmt.bpTarget,
    followUp: mgmt.followUp,
    disclaimer: DISCLAIMER
  }
}

/**
 * 降压药物推荐与禁忌筛查
 * @param {Object} params - {sbp, dbp, scr, potassium, age, gender, gout, pregnancy, bilateralRas, asthma, bradycardia, ...}
 * @returns {Object} 药物决策结果
 */
function drugDecision(params) {
  const { sbp, dbp } = params
  const grade = classifyBp(sbp, dbp)

  const potassium = params.potassium
  const scr = params.scr
  const age = params.age
  const gender = params.gender || 'male'

  const gout = params.gout || false
  const pregnancy = params.pregnancy || false
  const bilateralRas = params.bilateralRas || false
  const asthma = params.asthma || false
  const bradycardia = params.bradycardia || false
  const avBlock = params.avBlock || false
  const angioedema = params.angioedema || false
  const heartFailure = params.heartFailure || false
  const coronaryDisease = params.coronaryDisease || false
  const diabetes = params.diabetes || false
  const proteinuria = params.proteinuria || false

  const contraindicated = []
  const cautions = []
  const recommended = []
  const warnings = []

  // eGFR估算（简化CKD-EPI）
  let egfr = null
  if (scr && age) {
    const scrMg = scr / 88.4
    const k = gender === 'female' ? 0.7 : 0.9
    const alpha = gender === 'female' ? -0.241 : -0.302
    const multiplier = gender === 'female' ? 1.012 : 1.0
    egfr = Math.round(142 * Math.pow(Math.min(scrMg / k, 1), alpha) *
      Math.pow(Math.max(scrMg / k, 1), -1.200) *
      Math.pow(0.9938, age) * multiplier * 10) / 10
  }

  // === 绝对禁忌筛查 ===
  let aceiArbBlocked = false
  let thiazideBlocked = false
  let betaBlockerBlocked = false

  // ACEI/ARB
  const aceiArbBlockReasons = []
  if (pregnancy) {
    aceiArbBlockReasons.push('妊娠（可致胎儿肾发育异常）')
    aceiArbBlocked = true
  }
  if (bilateralRas) {
    aceiArbBlockReasons.push('双侧肾动脉狭窄（可致急性肾衰竭）')
    aceiArbBlocked = true
  }
  if (potassium !== undefined && potassium !== null && potassium > 5.5) {
    aceiArbBlockReasons.push(`高钾血症(K⁺=${potassium}>5.5)`)
    aceiArbBlocked = true
  } else if (potassium !== undefined && potassium !== null && potassium > 5.0) {
    cautions.push(`血钾偏高(K⁺=${potassium}>5.0)，ACEI/ARB需监测`)
    aceiArbBlocked = true
  }
  if (aceiArbBlockReasons.length > 0) {
    contraindicated.push('ACEI/ARB：' + aceiArbBlockReasons.join('；'))
  }

  // 噻嗪类利尿剂
  if (gout) {
    contraindicated.push('噻嗪类利尿剂/氢氯噻嗪：痛风病史，可诱发急性发作')
    thiazideBlocked = true
  }
  if (potassium !== undefined && potassium !== null && potassium < 3.5) {
    cautions.push(`低钾血症(K⁺=${potassium}<3.5)，噻嗪类需慎用，应先纠正低钾`)
    thiazideBlocked = true
  }
  if (egfr !== null && egfr < 30) {
    contraindicated.push(`噻嗪类利尿剂：eGFR=${egfr}<30，噻嗪类无效，需换袢利尿剂(呋塞米)`)
    thiazideBlocked = true
  }

  // β受体阻滞剂
  if (asthma) {
    contraindicated.push('β受体阻滞剂：哮喘病史，可诱发支气管痉挛')
    betaBlockerBlocked = true
  }
  if (avBlock) {
    contraindicated.push('β受体阻滞剂：房室传导阻滞')
    betaBlockerBlocked = true
  }
  if (bradycardia) {
    contraindicated.push('β受体阻滞剂：心动过缓(HR<50)')
    betaBlockerBlocked = true
  }

  // === 构建推荐方案 ===
  if (pregnancy) {
    // 妊娠特殊路径
    recommended.push({ class: '中枢α₂激动剂', drug: '甲基多巴', dose: '250mg bid-tid', note: '妊娠高血压一线首选' })
    recommended.push({ class: 'α+β阻滞剂', drug: '拉贝洛尔', dose: '100mg bid', note: '妊娠高血压二线或联合' })
    recommended.push({ class: 'CCB', drug: '硝苯地平控释片', dose: '30mg qd', note: '妊娠高血压可用（控释剂型）' })
  } else if (heartFailure || coronaryDisease) {
    // 心衰/冠心病：β阻滞剂+ACEI/ARB
    if (!betaBlockerBlocked) {
      recommended.push({ class: 'β受体阻滞剂', drug: '比索洛尔', dose: '2.5-5mg qd', note: '冠心病/心衰核心药物' })
    }
    if (!aceiArbBlocked) {
      recommended.push({ class: 'ACEI', drug: '培哚普利', dose: '4-8mg qd', note: '冠心病/心衰改善预后' })
    }
    recommended.push({ class: 'CCB', drug: '氨氯地平', dose: '5mg qd', note: '联合降压确保达标' })
  } else {
    // 常规路径：CCB + ACEI/ARB (A+C首选)
    recommended.push({ class: 'CCB', drug: '氨氯地平', dose: '5mg qd', note: '一线基础降压，无绝对禁忌' })

    if (!aceiArbBlocked) {
      if (angioedema) {
        recommended.push({ class: 'ARB', drug: '缬沙坦', dose: '80-160mg qd', note: 'ACEI禁忌时替代(血管性水肿史)' })
      } else {
        recommended.push({ class: 'ACEI', drug: '培哚普利', dose: '4-8mg qd', note: 'RAAS阻断，A+C联合首选' })
      }
    } else if (!thiazideBlocked) {
      recommended.push({ class: '利尿剂', drug: '吲达帕胺', dose: '1.5mg qd', note: 'ACEI/ARB禁忌时的替代(C+D方案)' })
    } else {
      warnings.push('ACEI/ARB和利尿剂均存在禁忌，建议专科评估')
    }
  }

  // 3级高血压建议三联
  if (grade === 'grade3' && recommended.length >= 2 && !thiazideBlocked && !pregnancy) {
    recommended.push({ class: '利尿剂', drug: '吲达帕胺', dose: '1.5mg qd', note: '3级高血压建议尽早三联(A+C+D)' })
  }

  // eGFR提示
  if (egfr !== null && egfr < 60) {
    warnings.push(`eGFR=${egfr}<60（CKD 3期+），ACEI/ARB使用后1-2周应复查血钾肌酐`)
    if (egfr < 30) {
      warnings.push(`eGFR=${egfr}<30，容量管理应使用袢利尿剂(呋塞米)`)
    }
  }

  // 组合策略
  let strategy = ''
  if (!aceiArbBlocked) {
    strategy = 'A+C（ACEI/ARB + CCB）为中国高血压人群首选联合方案'
  } else if (!thiazideBlocked) {
    strategy = 'C+D（CCB + 利尿剂）为备选联合方案'
  } else {
    strategy = '需个体化制定方案，建议专科评估'
  }

  return {
    bpValue: `${sbp}/${dbp}`,
    bpGrade: grade,
    bpLabel: getBpLabel(grade),
    egfr,
    contraindicated: contraindicated.length > 0 ? contraindicated : ['无绝对禁忌'],
    cautions,
    recommended,
    combinationStrategy: strategy,
    warnings,
    disclaimer: DISCLAIMER
  }
}

// ===================================================================
// 后端 API 网络请求封装
// 连接部署在 Vercel 上的 Python API
// 开发环境用本地地址，上线前改为 Vercel 地址
// ===================================================================

const DEV_BASE_URL = 'http://127.0.0.1:5000'
const PROD_BASE_URL = 'https://你的项目名.vercel.app'  // ← 部署后替换为实际 Vercel 地址

const BASE_URL = DEV_BASE_URL  // 开发时用 DEV_BASE_URL，上线前改为 PROD_BASE_URL

/**
 * 调用后端 /assess_risk 接口
 * @param {Object} data - { sbp, dbp, age, gender, smoking, diabetes, tod, cvd, ... }
 * @returns {Promise<Object>}
 */
function fetchAssessRisk(data) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: BASE_URL + '/assess_risk',
      method: 'POST',
      header: { 'Content-Type': 'application/json' },
      data: data,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data)
        } else {
          reject(new Error('服务器返回错误：' + res.statusCode))
        }
      },
      fail: (err) => reject(err)
    })
  })
}

/**
 * 调用后端 /drug_decision 接口
 * @param {Object} data - { sbp, dbp, scr, potassium, gout, pregnancy, asthma, ... }
 * @returns {Promise<Object>}
 */
function fetchDrugDecision(data) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: BASE_URL + '/drug_decision',
      method: 'POST',
      header: { 'Content-Type': 'application/json' },
      data: data,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data)
        } else {
          reject(new Error('服务器返回错误：' + res.statusCode))
        }
      },
      fail: (err) => reject(err)
    })
  })
}

module.exports = {
  // 本地临床决策逻辑（离线可用）
  classifyBp,
  getBpLabel,
  countRiskFactors,
  assessRisk,
  drugDecision,
  DISCLAIMER,
  // 网络请求封装（连接后端 API）
  fetchAssessRisk,
  fetchDrugDecision,
  // 地址配置
  BASE_URL,
  DEV_BASE_URL,
  PROD_BASE_URL
}
