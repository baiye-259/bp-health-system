// 血压健康管理小程序
// 基于《中国高血压防治指南（2024年修订版）》
App({
  globalData: {
    // 用户信息
    userInfo: null,
    // 血压记录列表
    bpRecords: [],
    // 用药提醒
    medicationReminders: [],
    // 风险评估结果缓存
    lastRiskAssessment: null,
    // 知识库版本
    kbVersion: '3.0',
    // 免责声明
    disclaimer: '本小程序提供的内容仅用于辅助健康管理和科普参考，不构成医疗建议。所有治疗决策必须由执业医师结合患者具体情况制定。'
  },

  onLaunch() {
    // 从本地存储加载数据
    const records = wx.getStorageSync('bp_records')
    if (records) this.globalData.bpRecords = records

    const reminders = wx.getStorageSync('medication_reminders')
    if (reminders) this.globalData.medicationReminders = reminders

    console.log('血压健康管理小程序启动 V' + this.globalData.kbVersion)
  },

  // 保存血压记录到本地存储
  saveBpRecords() {
    wx.setStorageSync('bp_records', this.globalData.bpRecords)
  },

  // 添加血压记录
  addBpRecord(record) {
    record.id = Date.now()
    record.date = this.formatDate(new Date())
    this.globalData.bpRecords.unshift(record)
    this.saveBpRecords()
  },

  // 获取最新血压
  getLatestBp() {
    const records = this.globalData.bpRecords
    return records.length > 0 ? records[0] : null
  },

  // 格式化日期
  formatDate(date) {
    const y = date.getFullYear()
    const m = (date.getMonth() + 1).toString().padStart(2, '0')
    const d = date.getDate().toString().padStart(2, '0')
    const weekDays = ['日', '一', '二', '三', '四', '五', '六']
    const w = weekDays[date.getDay()]
    return `${y}年${m}月${d}日  周${w}`
  },

  // 格式化时间
  formatTime(date) {
    const h = date.getHours().toString().padStart(2, '0')
    const min = date.getMinutes().toString().padStart(2, '0')
    return `${h}:${min}`
  }
})
