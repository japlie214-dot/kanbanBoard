export function mountShow(container, engine, meta) {
  const W = 480;
  const H = 270;
  const duration = 19.6;
  const beats = [
    { label: 'Opening Rush Chaos', start: 0, end: 2.2, caption: 'Different words make orders clash', narration: 'Rush hour hits! Baker and Sign Painter shout different words.' },
    { label: 'Sticky-Note Guessing', start: 2.2, end: 4.5, caption: 'Loose sticky notes let names and prices drift', narration: 'First try: loose sticky notes. Everyone invents their own labels.' },
    { label: 'Inspector Halts Cart', start: 4.5, end: 7.0, caption: "Mismatched rules fail the Inspector's check", narration: 'A shiny treat rings up wrong! The Inspector halts the cart.' },
    { label: 'Master Dictionary Card', start: 7.0, end: 9.4, caption: 'One shared glossary locks every term', narration: "The fix: one Master Dictionary Card—that's the Domain Glossary." },
    { label: 'Four Exact Weather Words', start: 9.4, end: 12.0, caption: 'Sunny, Breezy (+15%), Rainy, Cold Snap', narration: 'Four exact weather words lock daily prices, supplies, and chill.' },
    { label: 'Golden Egg and Auto-Feeder', start: 12.0, end: 14.6, caption: 'Golden Egg = 3x; Auto-Feeder = 45 coins, 2x gold rate', narration: 'Three-x Golden Eggs and the forty-five-coin Auto-Feeder stay exact.' },
    { label: 'Rolling Cart Packed', start: 14.6, end: 17.2, caption: 'app.html + game.css + game.js -> farm.html (22 IDs)', narration: 'Sign Painter, Baker, and Inspector pack into one Henhouse Bundle!' },
    { label: 'Code Speaks One Language', start: 17.2, end: 19.6, caption: 'Shared terms lock UI, simulation, tests, and bundle', narration: 'Shared glossary terms keep UI, game rules, and tests aligned.' }
  ];

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, p) => a + (b - a) * p;
  const smooth = (p) => {
    const c = clamp(p, 0, 1);
    return c * c * (3 - 2 * c);
  };
  const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
  const spring = (p) => engine.easeSpring(clamp(p, 0, 1));

  function roundRect(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  function drawBackdrop(ctx, liveT) {
    const sky = ctx.createLinearGradient(0, 0, 0, 210);
    sky.addColorStop(0, '#bfe6ff');
    sky.addColorStop(0.65, '#e8f6ff');
    sky.addColorStop(1, '#fff3d6');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H);

    // Sun
    ctx.save();
    ctx.fillStyle = 'rgba(255, 224, 118, 0.45)';
    ctx.beginPath();
    ctx.arc(72, 54, 28 + Math.sin(liveT * 1.4) * 1.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffe076';
    ctx.beginPath();
    ctx.arc(72, 54, 18, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Drifting clouds
    const clouds = [
      { x: 130, y: 48, s: 0.9, spd: 4 },
      { x: 310, y: 40, s: 1.1, spd: 3 },
      { x: 420, y: 62, s: 0.75, spd: 5 }
    ];
    ctx.fillStyle = 'rgba(255,255,255,0.82)';
    for (let i = 0; i < clouds.length; i++) {
      const c = clouds[i];
      const cx = ((c.x + liveT * c.spd) % (W + 100)) - 50;
      ctx.save();
      ctx.translate(cx, c.y);
      ctx.scale(c.s, c.s);
      ctx.beginPath();
      ctx.arc(0, 0, 14, 0, Math.PI * 2);
      ctx.arc(15, -4, 17, 0, Math.PI * 2);
      ctx.arc(31, 0, 13, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Distant neighborhood rooftops
    ctx.fillStyle = '#d9e3ea';
    const houses = [
      [0, 152, 62, 56], [56, 138, 54, 70], [115, 160, 48, 48],
      [330, 146, 58, 62], [385, 134, 52, 74], [435, 154, 50, 54]
    ];
    for (let i = 0; i < houses.length; i++) {
      const [hx, hy, hw, hh] = houses[i];
      ctx.fillRect(hx, hy, hw, hh);
      ctx.beginPath();
      ctx.moveTo(hx - 4, hy);
      ctx.lineTo(hx + hw * 0.5, hy - 18);
      ctx.lineTo(hx + hw + 4, hy);
      ctx.closePath();
      ctx.fill();
    }

    // Sidewalk & street
    ctx.fillStyle = '#e7dccb';
    ctx.fillRect(0, 206, W, 64);
    ctx.fillStyle = '#d3c4af';
    ctx.fillRect(0, 206, W, 4);
    ctx.fillStyle = '#c4b39c';
    for (let x = 20; x < W; x += 64) {
      ctx.fillRect(x, 224, 34, 3);
    }
  }

  function drawPerson(ctx, x, y, opts) {
    const { shirt, hat, mood, bob, armAngle, prop, label } = opts;
    ctx.save();
    ctx.translate(x, y + bob);

    // Shadow
    ctx.fillStyle = 'rgba(40,30,20,0.16)';
    ctx.beginPath();
    ctx.ellipse(0, 42 - bob, 14, 4, 0, 0, Math.PI * 2);
    ctx.fill();

    // Legs
    ctx.strokeStyle = '#3c4556';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(-5, 24); ctx.lineTo(-6, 40);
    ctx.moveTo(5, 24); ctx.lineTo(6, 40);
    ctx.stroke();

    // Torso
    ctx.fillStyle = shirt;
    roundRect(ctx, -11, 2, 22, 24, 7);
    ctx.fill();
    ctx.strokeStyle = '#2d3138';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Apron for baker
    if (hat === 'chef') {
      ctx.fillStyle = '#ffffff';
      roundRect(ctx, -8, 6, 16, 19, 4);
      ctx.fill();
    }

    // Head
    ctx.fillStyle = '#ffd6b0';
    ctx.beginPath();
    ctx.arc(0, -10, 11, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#2d3138';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Eyes & mouth
    ctx.fillStyle = '#24272c';
    ctx.beginPath();
    ctx.arc(-3.5, -11, 1.5, 0, Math.PI * 2);
    ctx.arc(3.5, -11, 1.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = '#24272c';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    if (mood === 'shout') {
      ctx.arc(0, -5, 3, 0, Math.PI * 2);
    } else if (mood === 'stern') {
      ctx.moveTo(-3.5, -5); ctx.lineTo(3.5, -6);
    } else if (mood === 'confused') {
      ctx.moveTo(-3, -5); ctx.quadraticCurveTo(0, -7, 3, -5);
    } else {
      ctx.arc(0, -7, 4, 0.15 * Math.PI, 0.85 * Math.PI);
    }
    ctx.stroke();

    // Hats
    if (hat === 'chef') {
      ctx.fillStyle = '#ffffff';
      ctx.strokeStyle = '#2d3138';
      ctx.lineWidth = 1.4;
      roundRect(ctx, -9, -25, 18, 8, 3);
      ctx.fill(); ctx.stroke();
      ctx.beginPath();
      ctx.arc(-5, -27, 6, 0, Math.PI * 2);
      ctx.arc(0, -30, 7, 0, Math.PI * 2);
      ctx.arc(5, -27, 6, 0, Math.PI * 2);
      ctx.fill(); ctx.stroke();
    } else if (hat === 'beret') {
      ctx.fillStyle = '#d9534f';
      ctx.strokeStyle = '#2d3138';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.ellipse(-1, -21, 13, 5.5, -0.15, 0, Math.PI * 2);
      ctx.fill(); ctx.stroke();
    } else if (hat === 'visor') {
      ctx.fillStyle = '#2d5a88';
      ctx.strokeStyle = '#1d2633';
      ctx.lineWidth = 1.4;
      roundRect(ctx, -10, -23, 20, 7, 3);
      ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#1b3857';
      ctx.fillRect(-11, -17, 16, 3);
    }

    // Arm + prop
    ctx.save();
    ctx.translate(9, 8);
    ctx.rotate(armAngle || 0);
    ctx.strokeStyle = '#ffd6b0';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, 0); ctx.lineTo(10, -4);
    ctx.stroke();
    if (prop === 'spoon') {
      ctx.strokeStyle = '#8b5a2b';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(10, -4); ctx.lineTo(18, -14);
      ctx.stroke();
      ctx.fillStyle = '#a8703b';
      ctx.beginPath();
      ctx.ellipse(20, -16, 4, 3, -0.7, 0, Math.PI * 2);
      ctx.fill();
    } else if (prop === 'brush') {
      ctx.strokeStyle = '#734b24';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(10, -4); ctx.lineTo(19, -12);
      ctx.stroke();
      ctx.fillStyle = '#e85d3f';
      ctx.beginPath();
      ctx.arc(20, -13, 3, 0, Math.PI * 2);
      ctx.fill();
    } else if (prop === 'clipboard') {
      ctx.fillStyle = '#c58b4e';
      roundRect(ctx, 7, -15, 13, 17, 2);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(9, -12, 9, 12);
    }
    ctx.restore();

    if (label) {
      ctx.fillStyle = 'rgba(32, 37, 45, 0.85)';
      roundRect(ctx, -28, 45 - bob, 56, 13, 4);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 8px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(label, 0, 51.5 - bob);
    }
    ctx.restore();
  }

  function drawSpeech(ctx, x, y, text, bg, fg) {
    ctx.save();
    ctx.font = 'bold 10px system-ui, sans-serif';
    const w = Math.max(44, ctx.measureText(text).width + 14);
    const h = 20;
    ctx.fillStyle = bg || '#ffffff';
    ctx.strokeStyle = '#2d3138';
    ctx.lineWidth = 1.5;
    roundRect(ctx, x - w * 0.5, y - h, w, h, 7);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = fg || '#22262c';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, x, y - h * 0.5);
    ctx.restore();
  }

  function drawCart(ctx, x, y, wheelAngle, binsProgress, glow) {
    ctx.save();
    ctx.translate(x, y);

    if (glow > 0) {
      ctx.save();
      ctx.strokeStyle = 'rgba(255, 200, 64, ' + (0.45 * glow).toFixed(2) + ')';
      ctx.lineWidth = 6;
      roundRect(ctx, -90, -76, 180, 126, 12);
      ctx.stroke();
      ctx.restore();
    }

    // Cart body
    ctx.fillStyle = '#f5e4c8';
    ctx.strokeStyle = '#5a3d24';
    ctx.lineWidth = 2;
    roundRect(ctx, -82, 0, 164, 48, 6);
    ctx.fill(); ctx.stroke();

    // Counter top
    ctx.fillStyle = '#c48347';
    roundRect(ctx, -88, -8, 176, 10, 4);
    ctx.fill(); ctx.stroke();

    // Awning poles
    ctx.strokeStyle = '#5a3d24';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(-76, -8); ctx.lineTo(-76, -54);
    ctx.moveTo(76, -8); ctx.lineTo(76, -54);
    ctx.stroke();

    // Striped awning
    const stripes = 8;
    const sw = 172 / stripes;
    for (let i = 0; i < stripes; i++) {
      ctx.fillStyle = i % 2 === 0 ? '#e25845' : '#fff8ec';
      ctx.beginPath();
      ctx.moveTo(-86 + i * sw, -54);
      ctx.lineTo(-86 + (i + 1) * sw, -54);
      ctx.lineTo(-86 + (i + 1) * sw, -68);
      ctx.lineTo(-86 + i * sw, -68);
      ctx.closePath();
      ctx.fill();
    }
    ctx.strokeStyle = '#5a3d24';
    ctx.lineWidth = 2;
    roundRect(ctx, -86, -68, 172, 16, 4);
    ctx.stroke();

    // 22 Labeled bins grid on lower cart
    ctx.fillStyle = '#dfd0b8';
    roundRect(ctx, -74, 8, 148, 32, 4);
    ctx.fill();
    const cols = 11;
    const rows = 2;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const idx = r * cols + c;
        const p = clamp((binsProgress * 24 - idx) * 0.6, 0, 1);
        const bx = -70 + c * 13;
        const by = 11 + r * 14 - (1 - p) * 14;
        ctx.save();
        ctx.globalAlpha = 0.25 + 0.75 * p;
        ctx.fillStyle = p > 0.8 ? '#72b879' : '#b7a994';
        roundRect(ctx, bx, by, 10.5, 11, 2);
        ctx.fill();
        if (p > 0.8) {
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(bx + 2, by + 4, 6.5, 2.5);
        }
        ctx.restore();
      }
    }

    // Wheels
    const wheels = [-54, 54];
    for (let i = 0; i < wheels.length; i++) {
      ctx.save();
      ctx.translate(wheels[i], 50);
      ctx.rotate(wheelAngle);
      ctx.fillStyle = '#4a3525';
      ctx.beginPath();
      ctx.arc(0, 0, 12, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#d4a66a';
      ctx.beginPath();
      ctx.arc(0, 0, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#4a3525';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(-7, 0); ctx.lineTo(7, 0);
      ctx.moveTo(0, -7); ctx.lineTo(0, 7);
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore();
  }

  function drawStickyNote(ctx, x, y, rot, color, text) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.fillStyle = color;
    ctx.strokeStyle = 'rgba(0,0,0,0.22)';
    ctx.lineWidth = 1;
    ctx.fillRect(-13, -12, 26, 24);
    ctx.strokeRect(-13, -12, 26, 24);
    ctx.fillStyle = '#2d2a26';
    ctx.font = 'bold 8px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 0, 0);
    ctx.restore();
  }

  function drawGlossaryCard(ctx, x, y, scale, glow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    if (glow > 0) {
      ctx.fillStyle = 'rgba(255, 212, 71, ' + (0.35 * glow).toFixed(2) + ')';
      roundRect(ctx, -84, -52, 168, 104, 12);
      ctx.fill();
    }
    ctx.fillStyle = '#fffdf5';
    ctx.strokeStyle = '#c89b3c';
    ctx.lineWidth = 2.5;
    roundRect(ctx, -78, -46, 156, 92, 9);
    ctx.fill(); ctx.stroke();

    // Laminated sheen
    ctx.fillStyle = 'rgba(255,255,255,0.55)';
    ctx.beginPath();
    ctx.moveTo(-66, -44); ctx.lineTo(-42, -44); ctx.lineTo(-68, 44); ctx.lineTo(-76, 44);
    ctx.closePath(); ctx.fill();

    // Header strip
    ctx.fillStyle = '#2b5978';
    roundRect(ctx, -72, -40, 144, 18, 4);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 9.5px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('MASTER DICTIONARY CARD', 0, -31);
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      // 1. Full-bleed background outside camera
      drawBackdrop(ctx, liveT);

      // 2. Camera trajectory
      let camX = 240;
      let camY = 135;
      let camZoom = 1.0;

      if (t < 2.2) {
        const p = smooth(seg(t, 0, 2.2));
        camX = lerp(240, 232, p);
        camY = lerp(135, 138, p);
        camZoom = lerp(1.0, 1.13, p);
      } else if (t < 4.5) {
        const p = smooth(seg(t, 2.2, 4.5));
        camX = lerp(232, 258, p);
        camY = lerp(138, 144, p);
        camZoom = lerp(1.13, 1.17, p);
      } else if (t < 7.0) {
        const p = smooth(seg(t, 4.5, 5.4));
        const shake = (t > 5.3 && t < 6.0) ? engine.boilOffset(t, 11, 2.5) : 0;
        camX = lerp(258, 315, p) + shake;
        camY = lerp(144, 140, p);
        camZoom = lerp(1.17, 1.22, p);
      } else if (t < 9.4) {
        const p = smooth(seg(t, 7.0, 8.0));
        camX = lerp(315, 240, p);
        camY = lerp(140, 128, p);
        camZoom = lerp(1.22, 1.10, p);
      } else if (t < 12.0) {
        const p = smooth(seg(t, 9.4, 12.0));
        camX = lerp(225, 255, p);
        camY = 124;
        camZoom = 1.21;
      } else if (t < 14.6) {
        const p = smooth(seg(t, 12.0, 13.0));
        camX = lerp(255, 240, p);
        camY = 128;
        camZoom = lerp(1.21, 1.23, p);
      } else if (t < 17.2) {
        const p = smooth(seg(t, 14.6, 15.8));
        camX = 240;
        camY = lerp(128, 138, p);
        camZoom = lerp(1.23, 1.01, p);
      } else {
        camX = 240;
        camY = 136;
        camZoom = 1.03;
      }

      ctx.save();
      ctx.translate(W * 0.5, H * 0.5);
      ctx.scale(camZoom, camZoom);
      ctx.translate(-camX, -camY);

      // Cart & wheel motion
      const cartRoll = t >= 14.6 && t < 17.2 ? smooth(seg(t, 15.2, 17.0)) * 12 : 0;
      const cartX = 240 + (t >= 14.6 ? Math.sin(seg(t, 14.6, 17.2) * Math.PI) * 6 : 0);
      const binsProgress = t < 7.0 ? 0.12 : t < 14.6 ? 0.35 : smooth(seg(t, 14.8, 16.6));
      const cartGlow = t >= 17.2 ? 0.6 + 0.4 * Math.sin(liveT * 4) : 0;
      drawCart(ctx, cartX, 162, cartRoll, binsProgress, cartGlow);

      // Counter jars (beats 1..3)
      if (t < 7.0) {
        const jarXs = [188, 224, 260, 294];
        for (let i = 0; i < jarXs.length; i++) {
          ctx.fillStyle = i === 1 ? '#ffd85c' : '#fff5e1';
          ctx.strokeStyle = '#6c584c';
          ctx.lineWidth = 1.4;
          roundRect(ctx, jarXs[i] - 11, 132, 22, 22, 4);
          ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#a47148';
          ctx.fillRect(jarXs[i] - 9, 129, 18, 4);
        }
      }

      // Characters
      const bobA = Math.sin(liveT * 3.5) * 1.5;
      const bobB = Math.sin(liveT * 3.5 + 1.4) * 1.5;
      const bobC = Math.sin(liveT * 3.5 + 2.8) * 1.5;

      // Confused customer in Beat 1
      if (t < 2.3) {
        const custAlpha = 1 - smooth(seg(t, 1.9, 2.3));
        ctx.save();
        ctx.globalAlpha = custAlpha;
        drawPerson(ctx, 74, 166, {
          shirt: '#6ca0dc',
          hat: 'none',
          mood: 'confused',
          bob: bobC,
          armAngle: -0.2,
          label: 'Customer'
        });
        drawSpeech(ctx, 74, 136 + engine.boilOffset(liveT, 3, 2), '???', '#fff5b8', '#7a5900');
        ctx.restore();
      }

      // Head Baker (left)
      drawPerson(ctx, 126, 166, {
        shirt: '#f0a850',
        hat: 'chef',
        mood: t < 2.2 ? 'shout' : t < 7.0 ? 'stern' : 'happy',
        bob: bobA,
        armAngle: t < 2.2 ? Math.sin(liveT * 10) * 0.4 : (t >= 7.0 && t < 9.4 ? -0.35 : 0),
        prop: 'spoon',
        label: 'Head Baker'
      });

      // Sign Painter (right)
      drawPerson(ctx, 344, 166, {
        shirt: '#5eb59a',
        hat: 'beret',
        mood: t < 4.5 ? 'shout' : t < 7.0 ? 'confused' : 'happy',
        bob: bobB,
        armAngle: t < 4.5 ? Math.cos(liveT * 9) * 0.35 : (t >= 7.0 && t < 9.4 ? -0.5 : 0),
        prop: 'brush',
        label: 'Sign Painter'
      });

      // Clipboard Inspector (far right)
      const inspX = t < 4.5 ? 412 : lerp(412, 398, smooth(seg(t, 4.5, 5.2)));
      drawPerson(ctx, inspX, 166, {
        shirt: '#547aa5',
        hat: 'visor',
        mood: t >= 4.5 && t < 7.0 ? 'stern' : 'happy',
        bob: bobC,
        armAngle: t >= 4.5 && t < 7.0 ? -0.55 : 0.1,
        prop: 'clipboard',
        label: 'Inspector'
      });

      // Beat 1: Clashing shouts
      if (t < 2.2) {
        const pop = spring(seg(t, 0.1, 0.6));
        ctx.save();
        ctx.globalAlpha = pop;
        drawSpeech(ctx, 132, 118 + engine.boilOffset(liveT, 1, 1.5), '"Frosty!"', '#ffe4e1', '#9b2226');
        drawSpeech(ctx, 340, 118 + engine.boilOffset(liveT, 2, 1.5), '"Chilly!"', '#e0f2fe', '#0c4a6e');
        ctx.restore();
      }

      // Beat 2: Loose sticky notes slapped onto jars
      if (t >= 2.1 && t < 7.0) {
        const notes = [
          { x: 188, y: 142, rot: -0.14, col: '#fff176', txt: 'Warm', delay: 2.2 },
          { x: 224, y: 144, rot: 0.16, col: '#ffab91', txt: '2x?', delay: 2.55 },
          { x: 260, y: 140, rot: -0.09, col: '#fff176', txt: '30c', delay: 2.9 },
          { x: 294, y: 143, rot: 0.18, col: '#ce93d8', txt: '???', delay: 3.25 }
        ];
        for (let i = 0; i < notes.length; i++) {
          const n = notes[i];
          const np = spring(seg(t, n.delay, n.delay + 0.35));
          if (np > 0) {
            const flutter = Math.sin(liveT * 5 + i) * 0.04;
            drawStickyNote(ctx, n.x, n.y - (1 - np) * 26, n.rot + flutter, n.col, n.txt);
          }
        }
      }

      // Beat 3: Mismatch & Inspector Red X
      if (t >= 4.5 && t < 7.0) {
        const p = spring(seg(t, 4.6, 5.2));
        drawSpeech(ctx, 212, 112, 'Baker: 3x', '#fff7cc', '#7a5900');
        drawSpeech(ctx, 294, 112, 'Sign: 2x!', '#ffe4e1', '#9b2226');

        // Whistle sound waves
        const wp = (liveT * 2.5) % 1;
        ctx.strokeStyle = 'rgba(220, 53, 69, ' + (1 - wp).toFixed(2) + ')';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(inspX - 10, 148, 8 + wp * 16, Math.PI * 0.7, Math.PI * 1.3);
        ctx.stroke();

        // Big Red X stamp
        if (t >= 5.2) {
          const xp = spring(seg(t, 5.2, 5.55));
          ctx.save();
          ctx.translate(254, 128);
          ctx.scale(xp * 1.1, xp * 1.1);
          ctx.strokeStyle = '#d92b2b';
          ctx.lineWidth = 7;
          ctx.lineCap = 'round';
          ctx.beginPath();
          ctx.moveTo(-16, -16); ctx.lineTo(16, 16);
          ctx.moveTo(16, -16); ctx.lineTo(-16, 16);
          ctx.stroke();
          ctx.restore();
        }
      }

      // Beats 4..6: Hero Master Dictionary Card
      if (t >= 7.0 && t < 14.6) {
        const enter = spring(seg(t, 7.0, 7.6));
        const cardY = lerp(60, 112, enter);
        const cardScale = t < 9.4 ? 0.96 : 1.06;
        drawGlossaryCard(ctx, 240, cardY, cardScale, t >= 7.6 ? 0.6 : 0);

        if (t < 9.4) {
          ctx.fillStyle = '#2d3138';
          ctx.font = 'bold 10px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('One Canonical Term List', 240, cardY + 2);
          ctx.fillStyle = '#5c6470';
          ctx.font = '9px system-ui, sans-serif';
          ctx.fillText('UI  •  Rules  •  Checks', 240, cardY + 18);
        } else if (t < 12.0) {
          // Beat 5: Four exact weather words
          const tiles = [    
            { label: 'Sunny', sub: '1.0x', col: '#ffe07d', delay: 9.45 },
            { label: 'Breezy', sub: '+15%', col: '#b8e8fc', delay: 9.9 },
            { label: 'Rainy', sub: 'Forage', col: '#a8d5ba', delay: 10.35 },
            { label: 'Cold Snap', sub: 'Chill', col: '#d4d8f9', delay: 10.8 }
          ];
          for (let i = 0; i < tiles.length; i++) {
            const tp = spring(seg(t, tiles[i].delay, tiles[i].delay + 0.35));
            const tx = 178 + (i % 2) * 66;
            const ty = 104 + Math.floor(i / 2) * 26;
            ctx.save();
            ctx.translate(tx + 30, ty + 10);
            ctx.scale(tp, tp);
            ctx.fillStyle = tiles[i].col;
            ctx.strokeStyle = '#3d4856';
            ctx.lineWidth = 1.2;
            roundRect(ctx, -30, -10, 60, 21, 4);
            ctx.fill(); ctx.stroke();
            ctx.fillStyle = '#1f242c';
            ctx.font = 'bold 7.5px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText(tiles[i].label, 0, -1);
            ctx.font = '7px system-ui, sans-serif';
            ctx.fillText(tiles[i].sub, 0, 7.5);
            ctx.restore();
          }
        } else {
          // Beat 6: Golden Egg (3x) and Auto-Feeder (45 coins, 2x gold rate)
          const p1 = spring(seg(t, 12.0, 12.45));
          const p2 = spring(seg(t, 12.6, 13.05));

          // Left: 3x Golden Egg
          ctx.save();
          ctx.translate(198, 120);
          ctx.scale(p1, p1);
          ctx.fillStyle = '#fff3c4';
          ctx.strokeStyle = '#d49b1a';
          ctx.lineWidth = 1.5;
          roundRect(ctx, -32, -18, 64, 38, 6);
          ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#f5b700';
          ctx.beginPath();
          ctx.ellipse(0, -4, 7, 9, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = '#5c3c00';
          ctx.font = 'bold 8.5px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('Golden Egg 3x', 0, 13);
          ctx.restore();

          // Right: 45-coin Auto-Feeder
          ctx.save();
          ctx.translate(278, 120);
          ctx.scale(p2, p2);
          ctx.fillStyle = '#e7f5ea';
          ctx.strokeStyle = '#2e7d4f';
          ctx.lineWidth = 1.5;
          roundRect(ctx, -36, -18, 72, 38, 6);
          ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#2e7d4f';
          ctx.font = 'bold 8px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('Auto-Feeder', 0, -5);
          ctx.fillStyle = '#1d3b29';
          ctx.font = 'bold 7.5px system-ui, sans-serif';
          ctx.fillText('45c • 8%→16%', 0, 10);
          ctx.restore();
        }
      }

      // Beats 7..8: Card pinned on cart + green check + unified glow
      if (t >= 14.6) {
        const pinP = spring(seg(t, 14.6, 15.2));
        drawGlossaryCard(ctx, cartX, 124, 0.56 * pinP, t >= 17.2 ? 0.9 : 0.3);

        // Green Inspector checkmark
        const chkP = spring(seg(t, 15.6, 16.1));
        ctx.save();
        ctx.translate(cartX + 58, 124);
        ctx.scale(chkP, chkP);
        ctx.fillStyle = '#2e9e5b';
        ctx.beginPath();
        ctx.arc(0, 0, 12, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 3;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        ctx.beginPath();
        ctx.moveTo(-5, 0); ctx.lineTo(-1, 4); ctx.lineTo(6, -4);
        ctx.stroke();
        ctx.restore();

        if (t >= 17.2) {
          const pulse = (liveT * 1.4) % 1;
          ctx.strokeStyle = 'rgba(46, 158, 91, ' + (0.55 * (1 - pulse)).toFixed(2) + ')';
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.arc(cartX, 138, 42 + pulse * 48, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      ctx.restore();

      // 3. Safe HUD
      if (typeof engine.drawSafeHud === 'function') {
        engine.drawSafeHud(ctx, t, beats);
      }
    }
  });
}
