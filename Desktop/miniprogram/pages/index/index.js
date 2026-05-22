const app = getApp()
const api = require('../../utils/api')

Page({
  data: {
    currentDate: '',
    latestBp: null,
    bpGrade: '',
    riskLevel: '',
    riskColor: '',
    medicationCount: { taken: 0, total: 2 },
    showInput: false,
    inputSbp: '',
    inputDbp: '',
    disclaimer: app.globalData.disclaimer
  },

  onLoad() {
    this.updateDisplay()
  },

  onShow() {
    this.updateDisplay()
  },

  updateDisplay() {
    const now = new Date()
    const dateStr = app.formatDate(now)
    const latest = app.getLatestBp()

    let grade = '', riskLevel = '', riskColor = ''

    if (latest) {
      grade = api.classifyBp(latest.sbp, latest.dbp)
      const label = api.getBpLabel(grade)
      const result = api.assessRisk({
        sbp: latest.sbp,
        dbp: latest.dbp,
        age: app.globalData.userInfo?.age || 45,
        gender: app.globalData.userInfo?.gender || 'male',
        smoking: app.globalData.userInfo?.smoking || false
      })
      riskLevel = result.riskLevel
      riskColor = result.riskColor
    }

    this.setData({
      currentDate: dateStr,
      latestBp: latest,
      bpGrade: grade,
      riskLevel,
      riskColor
    })
  },

  // 显示血压输入弹窗
  showBpInput() {
    this.setData({ showInput: true, inputSbp: '', inputDbp: '' })
  },

  hideBpInput() {
    this.setData({ showInput: false })
  },

  onSbpInput(e) {
    this.setData({ inputSbp: e.detail.value })
  },

  onDbpInput(e) {
    this.setData({ inputDbp: e.detail.value })
  },

  // 记录血压
  recordBp() {
    const sbp = parseInt(this.data.inputSbp)
    const dbp = parseInt(this.data.inputDbp)

    if (!sbp || !dbp || sbp <= 0 || dbp <= 0 || sbp > 300 || dbp > 200) {
      wx.showToast({ title: '请输入有效的血压值', icon: 'none' })
      return
    }
    if (dbp >= sbp) {
      wx.showToast({ title: '舒张压不能≥收缩压', icon: 'none' })
      return
    }

    const now = new Date()
    app.addBpRecord({
      sbp,
      dbp,
      time: app.formatTime(now)
    })

    this.setData({ showInput: false })
    this.updateDisplay()
    wx.showToast({ title: '记录成功', icon: 'success' })
  },

  // 跳转页面
  goAssess() {
    wx.switchTab({ url: '/pages/assess/assess' })
  },

  goMedicine() {
    wx.switchTab({ url: '/pages/medicine/medicine' })
  },

  goKnowledge() {
    wx.switchTab({ url: '/pages/knowledge/knowledge' })
  }
})
