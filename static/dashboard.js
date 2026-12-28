const $ = id => document.getElementById(id);
let rounds = [];

function chart(id, key, top) {
  const c = $(id), g = c.getContext('2d'), left = 70, bottom = c.height - 24, width = c.width - left - 20;
  g.clearRect(0, 0, c.width, c.height);
  g.font = '12px system-ui';
  for (let i = 0; i <= 4; i++) {
    const y = bottom - (bottom - 12) * i / 4;
    g.strokeStyle = '#30363d';
    g.beginPath(); g.moveTo(left, y); g.lineTo(left + width, y); g.stroke();
    g.fillStyle = '#8b949e';
    g.fillText(Math.round(top * i / 4).toLocaleString(), 12, y + 4);
  }
  const x = i => left + 20 + i * (width - 40) / Math.max(7, rounds.length - 1);
  for (const [side, colour] of [['fixed', '#f85149'], ['retraining', '#3fb950']]) {
    g.strokeStyle = g.fillStyle = colour;
    g.lineWidth = 2;
    g.beginPath();
    rounds.forEach((r, i) => {
      const y = bottom - (bottom - 12) * key(r[side]) / top;
      i ? g.lineTo(x(i), y) : g.moveTo(x(i), y);
    });
    g.stroke();
    rounds.forEach((r, i) => {
      g.beginPath();
      g.arc(x(i), bottom - (bottom - 12) * key(r[side]) / top, 3.5, 0, 7);
      g.fill();
    });
  }
  g.fillStyle = '#8b949e';
  rounds.forEach((r, i) => g.fillText('R' + r.round, x(i) - 8, c.height - 6));
}

function draw() {
  const most = Math.max(100, ...rounds.flatMap(r => [r.fixed.stolen, r.retraining.stolen]));
  chart('stolen', s => s.stolen, most * 1.1);
  chart('caught', s => s.caught * 100, 100);
  $('feed').replaceChildren(...rounds.slice().reverse().map(r => {
    const t = r.retraining.tactic, li = document.createElement('li');
    li.textContent = `Round ${r.round}: ${t.count} payment(s) of ${t.size.toFixed(1)}x the victim's usual, ` +
      `${Math.round(t.gap)} min apart, around ${Math.floor(t.hour)}:00` +
      (t.warmup ? `, after a test payment ${t.warmup} days earlier` : '') +
      `. Blocked ${Math.round(r.retraining.caught * 100)}%, then ` +
      `${Math.round(r.retraining.caught_after * 100)}% after retraining.`;
    return li;
  }));
}

async function post(url) {
  const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  if (!res.ok) throw new Error('Server error ' + res.status);
  return res.json();
}

async function run(action) {
  const buttons = document.querySelectorAll('button');
  buttons.forEach(b => b.disabled = true);
  try {
    await action();
    $('status').textContent = '';
  } catch (err) {
    $('status').textContent = err.message;
  }
  buttons.forEach(b => b.disabled = false);
}

async function playRound() {
  $('status').textContent = 'Attacker is practising...';
  rounds.push(await post('/api/round'));
  draw();
}

$('one').onclick = () => run(playRound);
$('auto').onclick = () => run(async () => { for (let i = 0; i < 8; i++) await playRound(); });
$('reset').onclick = () => run(async () => { await post('/api/reset'); rounds = []; draw(); });
fetch('/api/history').then(r => r.json()).then(h => { rounds = h; draw(); });
