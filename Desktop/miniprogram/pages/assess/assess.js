const api = require('../../utils/api')

Page({
  data: {
    // 表单
    sbp: '',
    dbp: '',
    age: '',
    gender: 'male',
    genderIndex: 0,
    smoking: false,
    diabetes: false,
    dyslipidemia: false,
    obesity: false,
    familyHistory: false,
    cvd: false,
    ckd: false,
    tod: false,

    // 结果
    result: null,
    showResult: false
  },

  onInputSbp(e) { this.setData({ sbp: e.detail.value }) },
  onInputDbp(e) { this.setData({ dbp: e.detail.value }) },
  onInputAge(e) { this.setData({ age: e.detail.value }) },

  onGenderChange(e) {
    const idx = parseInt(e.detail.value)
    this.setData({ genderIndex: idx, gender: idx === 0 ? 'male' : 'female' })
  },

  // 快速录入预设
  usePreset(e) {
    const preset = e.currentTarget.dataset.preset
    const presets = {
      'low':      { sbp: '150', dbp: '95',  age: '40', smoking: false, diabetes: false, cvd: false, ckd: false, tod: false, dyslipidemia: false, obesity: false, familyHistory: false },
      'medium':   { sbp: '165', dbp: '105', age: '55', smoking: true,  diabetes: false, cvd: false, ckd: false, tod: false, dyslipidemia: false, obesity: false, familyHistory: false },
      'high':     { sbp: '150', dbp: '95',  age: '60', smoking: true,  diabetes: true,  cvd: true,  ckd: false, tod: true,  dyslipidemia: false, obesity: false, familyHistory: false }
    }
    const p = presets[preset]
    if (p) this.setData(p)
  },

  // 执行评估
  doAssess() {
    const { sbp, dbp, age, gender, smoking, diabetes, dyslipidemia, obesity, familyHistory, cvd, ckd, tod } = this.data

    if (!sbp || !dbp) {
      wx.showToast({ title: '请输入血压值', icon: 'none' })
      return
    }

    const result = api.assessRisk({
      sbp: parseInt(sbp),
      dbp: parseInt(dbp),
      age: parseInt(age) || undefined,
      gender,
      smoking,
      diabetes,
      dyslipidemia,
      obesity,
      familyHistory,
      cvd,
      ckd,
      tod
    })

    this.setData({ result, showResult: true })
    wx.pageScrollTo({ scrollTop: 400, duration: 300 })
  },

  reset() {
    this.setData({
      sbp: '', dbp: '', age: '',
      smoking: false, diabetes: false, dyslipidemia: false,
      obesity: false, familyHistory: false,
      cvd: false, ckd: false, tod: false,
      showResult: false, result: null
    })
  }
})
