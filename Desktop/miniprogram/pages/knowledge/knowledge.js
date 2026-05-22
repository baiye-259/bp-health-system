const kb = require('../../utils/kb')

Page({
  data: {
    activeTab: 0,  // 0=西医 1=中医 2=锻炼 3=FAQ
    tabs: ['西医治疗', '中医辨证', '康复锻炼', '常见问答'],

    // 西医
    drugClasses: kb.drugClasses,
    combinations: kb.combinations,
    nonPharma: kb.nonPharmacological,
    bp722: kb.bp722,

    // 中医
    tcmSyndromes: kb.tcmSyndromes,
    expandedSyndrome: null,

    // 锻炼
    exercises: kb.exercises,

    // FAQ
    faq: kb.faq,
    expandedFaq: null
  },

  switchTab(e) {
    const idx = parseInt(e.currentTarget.dataset.index)
    this.setData({ activeTab: idx, expandedSyndrome: null, expandedFaq: null })
  },

  toggleSyndrome(e) {
    const idx = parseInt(e.currentTarget.dataset.index)
    this.setData({
      expandedSyndrome: this.data.expandedSyndrome === idx ? null : idx
    })
  },

  toggleFaq(e) {
    const idx = parseInt(e.currentTarget.dataset.index)
    this.setData({
      expandedFaq: this.data.expandedFaq === idx ? null : idx
    })
  }
})
