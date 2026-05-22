const app = getApp()

Page({
  data: {
    bpRecords: [],
    bpClassification: [
      { grade: 'ideal', label: '理想血压', sbp: '<120', dbp: '<80' },
      { grade: 'normal', label: '正常血压', sbp: '120-129', dbp: '80-84' },
      { grade: 'normal_high', label: '正常高值', sbp: '130-139', dbp: '85-89' },
      { grade: 'grade1', label: '1级高血压', sbp: '140-159', dbp: '90-99' },
      { grade: 'grade2', label: '2级高血压', sbp: '160-179', dbp: '100-109' },
      { grade: 'grade3', label: '3级高血压', sbp: '≥180', dbp: '≥110' }
    ]
  },

  onShow() {
    this.setData({
      bpRecords: app.globalData.bpRecords.slice(0, 20)
    })
  },

  // 删除记录
  deleteRecord(e) {
    const id = e.currentTarget.dataset.id
    wx.showModal({
      title: '确认删除',
      content: '确定要删除这条血压记录吗？',
      success: (res) => {
        if (res.confirm) {
          app.globalData.bpRecords = app.globalData.bpRecords.filter(r => r.id !== id)
          app.saveBpRecords()
          this.setData({
            bpRecords: app.globalData.bpRecords.slice(0, 20)
          })
          wx.showToast({ title: '已删除', icon: 'success' })
        }
      }
    })
  },

  // 清空所有记录
  clearAll() {
    wx.showModal({
      title: '确认清空',
      content: '确定要删除所有血压记录吗？此操作不可撤销。',
      success: (res) => {
        if (res.confirm) {
          app.globalData.bpRecords = []
          app.saveBpRecords()
          this.setData({ bpRecords: [] })
          wx.showToast({ title: '已清空', icon: 'success' })
        }
      }
    })
  }
})
