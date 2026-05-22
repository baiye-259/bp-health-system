const api = require('../../utils/api')

Page({
  data: {
    sbp: '', dbp: '',
    scr: '', potassium: '', age: '',
    gout: false, pregnancy: false, bilateralRas: false,
    asthma: false, bradycardia: false, diabetes: false,
    heartFailure: false, coronaryDisease: false, proteinuria: false,
    result: null, showResult: false
  },

  onInputSbp(e) { this.setData({ sbp: e.detail.value }) },
  onInputDbp(e) { this.setData({ dbp: e.detail.value }) },
  onInputScr(e) { this.setData({ scr: e.detail.value }) },
  onInputPotassium(e) { this.setData({ potassium: e.detail.value }) },
  onInputAge(e) { this.setData({ age: e.detail.value }) },

  toggle(e) {
    const key = e.currentTarget.dataset.key
    const val = !this.data[key]
    this.setData({ [key]: val })
  },

  // 快速预设
  usePreset(e) {
    const preset = e.currentTarget.dataset.preset
    const presets = {
      'normal':   { sbp: '155', dbp: '95', scr: '80', potassium: '4.2', age: '45', gout: false, pregnancy: false, bilateralRas: false, asthma: false },
      'gout':     { sbp: '160', dbp: '95', scr: '85', potassium: '4.0', age: '50', gout: true,  pregnancy: false, bilateralRas: false, asthma: false },
      'pregnancy':{ sbp: '150', dbp: '95', scr: '55', potassium: '4.0', age: '30', gout: false, pregnancy: true,  bilateralRas: false, asthma: false },
      'asthma':   { sbp: '155', dbp: '98', scr: '90', potassium: '3.2', age: '40', gout: false, pregnancy: false, bilateralRas: false, asthma: true }
    }
    const p = presets[preset]
    if (p) {
      this.setData(Object.assign({
        diabetes: false, heartFailure: false, coronaryDisease: false, proteinuria: false, bradycardia: false
      }, p))
    }
  },

  doDecision() {
    const { sbp, dbp } = this.data
    if (!sbp || !dbp) {
      wx.showToast({ title: '请输入血压值', icon: 'none' })
      return
    }

    const params = {
      sbp: parseInt(sbp), dbp: parseInt(dbp),
      scr: this.data.scr ? parseFloat(this.data.scr) : undefined,
      potassium: this.data.potassium ? parseFloat(this.data.potassium) : undefined,
      age: this.data.age ? parseInt(this.data.age) : undefined,
      gout: this.data.gout,
      pregnancy: this.data.pregnancy,
      bilateralRas: this.data.bilateralRas,
      asthma: this.data.asthma,
      bradycardia: this.data.bradycardia,
      diabetes: this.data.diabetes,
      heartFailure: this.data.heartFailure,
      coronaryDisease: this.data.coronaryDisease,
      proteinuria: this.data.proteinuria
    }

    const result = api.drugDecision(params)
    this.setData({ result, showResult: true })
    wx.pageScrollTo({ scrollTop: 400, duration: 300 })
  },

  reset() {
    this.setData({
      sbp: '', dbp: '', scr: '', potassium: '', age: '',
      gout: false, pregnancy: false, bilateralRas: false,
      asthma: false, bradycardia: false, diabetes: false,
      heartFailure: false, coronaryDisease: false, proteinuria: false,
      showResult: false, result: null
    })
  }
})
