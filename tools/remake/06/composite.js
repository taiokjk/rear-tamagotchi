// Composite house/06 (+furnishable) with world-model layout and sprites (raw, unskinned) for review.
const M = require('../../../web/phone/world-model.js');
const { execFileSync } = require('child_process');
for (const v of ['', 'furnishable/']) {
  const src = 'resources/img/background/house/' + v + '06.png';
  const L = M.layoutFor(src);
  console.log(JSON.stringify({ src, L }));
}
