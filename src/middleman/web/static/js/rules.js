/* Browser port of middleman.domain.rules.decide_money, used only by the solo demo.
   tests/fixtures/rules_vectors.json is run against BOTH this file and the Python
   original so the two cannot drift apart. */
(function (root) {
  'use strict';
  function conflicts(a, b) {
    var bMap = {};
    b.forEach(function (c) { bMap[c[0]] = c[1]; });
    return a.some(function (c) {
      var other = bMap[c[0]];
      return other !== undefined && other !== c[1];
    });
  }
  function decideMoney(payer, receiver) {
    if (!(payer.amount >= 1) || !(receiver.amount >= 1)) {
      throw new Error('amounts must be positive');
    }
    var moneyOk = payer.amount >= receiver.amount;
    var clash = conflicts(payer.conditions || [], receiver.conditions || []);
    return moneyOk && !clash ? 'overlap' : 'no_overlap';
  }
  root.MMRules = { decideMoney: decideMoney };
})(window);
