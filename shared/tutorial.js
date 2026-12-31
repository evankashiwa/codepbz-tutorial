(() => {
  const byId = (id) => document.getElementById(id);
  const IS_EN = /^en(?:$|[-_])/i.test((document.documentElement.lang || '').trim());
  const T = IS_EN
    ? {
        fitWindow: 'Fit to Window',
        actualSize: 'Actual Size',
        screenshotPreview: 'Image Preview',
        play: 'Play',
        pause: 'Pause',
        replay: 'Replay',
        mute: 'Mute',
        unmute: 'Unmute',
        fullscreen: 'Fullscreen',
        exitFullscreen: 'Exit Fullscreen',
        switchView: 'Compare Views',
        copyCode: 'Copy',
        copiedCode: 'Copied',
        copyFailed: 'Failed',
        copyCodeAria: 'Copy code snippet',
        matchCount: (n) => `${n} ${n === 1 ? 'match' : 'matches'}`,
        noMatches: 'No matches found. Try a shorter keyword.',
        sectionCount: (n) => `${n} ${n === 1 ? 'section' : 'sections'} indexed`,
      }
    : {
        fitWindow: '适合窗口',
        actualSize: '原图大小',
        screenshotPreview: '截图预览',
        play: '播放',
        pause: '暂停',
        replay: '重播',
        mute: '静音',
        unmute: '取消静音',
        fullscreen: '全屏',
        exitFullscreen: '退出全屏',
        switchView: '切换对比',
        copyCode: '复制',
        copiedCode: '已复制',
        copyFailed: '复制失败',
        copyCodeAria: '复制代码片段',
        matchCount: (n) => `${n} 项匹配`,
        noMatches: '未找到匹配内容，可尝试更短关键词。',
        sectionCount: (n) => `共 ${n} 个章节索引`,
      };

  // 0. Zero-dependency offline syntax highlighter (C++ & PowerShell/Shell) & copy button
  const escHtml = (s) =>
    s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const CPP_RE = new RegExp(
    [
      '(\\/\\*[\\s\\S]*?\\*\\/)', // 1: block comment
      '(\\/\\/[^\\n]*)', // 2: line comment
      '(^[ \\t]*#[ \\t]*\\w+[^\\n]*)', // 3: preprocessor directive
      '("(?:\\\\.|[^"\\\\])*"|\'(?:\\\\.|[^\'\\\\])*\')', // 4: string / char literal
      '(\\b(?:0x[0-9a-fA-F]+|\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?[fFuUlL]*)\\b)', // 5: number
      '(\\b(?:auto|bool|break|case|catch|char|class|const|constexpr|continue|default|delete|do|double|else|enum|explicit|extern|false|float|for|friend|if|inline|int|long|mutable|namespace|new|noexcept|nullptr|operator|override|private|protected|public|return|short|signed|sizeof|static|static_assert|static_cast|dynamic_cast|reinterpret_cast|const_cast|struct|switch|template|this|throw|true|try|typedef|typename|union|unsigned|using|virtual|void|volatile|while|final|uint8|uint16|uint32|uint64|int8|int16|int32|int64|size_t)\\b)', // 6: C++ keyword
      '(\\b(?:UPROPERTY|UFUNCTION|UCLASS|USTRUCT|UENUM|GENERATED_BODY|TEXT|UE_LOG|check|ensure|Super|ThisClass|FORCEINLINE)\\b)', // 7: UE macro/special
      '(\\b[AUFESIT][A-Z][A-Za-z0-9_]*\\b)', // 8: UE/C++ type or enum
      '(\\b[A-Za-z_][A-Za-z0-9_]*(?=\\s*\\())', // 9: function name
    ].join('|'),
    'gm'
  );

  const highlightCpp = (src) =>
    src.replace(CPP_RE, (m, block, line, pre, str, num, kw, mac, type, fn) => {
      const e = escHtml(m);
      if (block || line) return `<span class="tok-com">${e}</span>`;
      if (pre) return `<span class="tok-pre">${e}</span>`;
      if (str) return `<span class="tok-str">${e}</span>`;
      if (num) return `<span class="tok-num">${e}</span>`;
      if (kw) return `<span class="tok-kw">${e}</span>`;
      if (mac) return `<span class="tok-mac">${e}</span>`;
      if (type) return `<span class="tok-type">${e}</span>`;
      if (fn) return `<span class="tok-fn">${e}</span>`;
      return e;
    });

  const SHELL_RE = new RegExp(
    [
      '((?:^|[ \\t])#[^\\n]*)', // 1: comment
      '("(?:\\\\.|[^"\\\\])*"|\'[^\']*\')', // 2: string
      '(\\$[A-Za-z0-9_:]+)', // 3: variable
      '((?<=[ \\t])-[A-Za-z][A-Za-z0-9_-]*)', // 4: CLI flag
      '(\\b\\d+(?:\\.\\d+)?\\b)', // 5: number
    ].join('|'),
    'gm'
  );

  const highlightShell = (src) =>
    src.replace(SHELL_RE, (m, com, str, v, flag, num) => {
      const e = escHtml(m);
      if (com) return `<span class="tok-com">${e}</span>`;
      if (str) return `<span class="tok-str">${e}</span>`;
      if (v) return `<span class="tok-type">${e}</span>`;
      if (flag) return `<span class="tok-kw">${e}</span>`;
      if (num) return `<span class="tok-num">${e}</span>`;
      return e;
    });

  const copyText = async (text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;';
    document.body.append(ta);
    ta.select();
    const ok = document.execCommand('copy');
    ta.remove();
    if (!ok) throw new Error('execCommand copy failed');
  };

  for (const code of document.querySelectorAll('details.source pre code, pre code[class*="language-"]')) {
    if (code.dataset.highlighted) continue;
    const raw = code.textContent || '';
    const isShell = /language-(ps1|powershell|bash|sh|shell)\b/.test(code.className) || !!code.closest('details.shell');
    code.innerHTML = isShell ? highlightShell(raw) : highlightCpp(raw);
    code.dataset.highlighted = '1';

    const pre = code.parentElement;
    if (pre && pre.tagName === 'PRE' && !pre.parentElement?.classList.contains('code-wrap')) {
      const wrap = document.createElement('div');
      wrap.className = 'code-wrap';
      pre.parentNode.insertBefore(wrap, pre);
      wrap.append(pre);

      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'code-copy';
      copyBtn.textContent = T.copyCode;
      copyBtn.setAttribute('aria-label', T.copyCodeAria);
      let resetTimer = 0;
      copyBtn.addEventListener('click', () => {
        clearTimeout(resetTimer);
        copyText(code.textContent || '')
          .then(() => {
            copyBtn.textContent = T.copiedCode;
            copyBtn.classList.add('copied');
          })
          .catch(() => {
            copyBtn.textContent = T.copyFailed;
            copyBtn.classList.remove('copied');
          })
          .finally(() => {
            resetTimer = window.setTimeout(() => {
              copyBtn.textContent = T.copyCode;
              copyBtn.classList.remove('copied');
            }, 1800);
          });
      });
      wrap.append(copyBtn);
    }
  }

  // 1. Lightbox viewer for all .photo buttons
  const viewer = byId('viewer');
  if (viewer) {
    const bigPic = document.createElement('img');
    const holder = byId('photoHolder');
    const picName = byId('pictureName');
    const zoomBtn = byId('zoom');
    const dismissBtn = byId('dismiss');
    let focusPoint = [0.5, 0.5];

    const resizePhoto = (full) => {
      viewer.classList.toggle('full', full);
      if (zoomBtn) zoomBtn.textContent = full ? T.fitWindow : T.actualSize;
      if (full) {
        const barH = viewer.querySelector('.dbar')?.offsetHeight || 48;
        viewer.scrollTo(
          focusPoint[0] * bigPic.clientWidth - viewer.clientWidth / 2,
          focusPoint[1] * bigPic.clientHeight - (viewer.clientHeight - barH) / 2
        );
      } else {
        viewer.scrollTo(0, 0);
      }
    };

    for (const btn of document.querySelectorAll('button.photo')) {
      btn.addEventListener('click', () => {
        const img = btn.querySelector('img');
        if (!img) return;
        focusPoint = (btn.dataset.focus || '0.5,0.5').split(',').map(Number);
        holder.replaceChildren(bigPic);
        bigPic.src = img.currentSrc || img.src;
        bigPic.alt = img.alt;
        if (picName) picName.textContent = img.alt || T.screenshotPreview;
        resizePhoto(false);
        viewer.showModal();
        if (dismissBtn) dismissBtn.focus();
        document.body.style.overflow = 'hidden';
      });
    }

    if (zoomBtn) zoomBtn.onclick = bigPic.onclick = () => resizePhoto(!viewer.classList.contains('full'));
    if (dismissBtn) dismissBtn.onclick = () => viewer.close();
    viewer.addEventListener('close', () => { document.body.style.overflow = ''; });
    viewer.addEventListener('click', (e) => { if (e.target === viewer) viewer.close(); });
  }

  // 2. Multi-Video Demo Deck (supports playback speed, scrubbing, and chapter/keyframe jumps)
  let activeAudioClip = null;
  for (const board of document.querySelectorAll('.video-board')) {
    const clip = board.querySelector('video');
    const deck = board.querySelector('.video-deck');
    const playBtn = board.querySelector('.deck-play');
    const muteBtn = board.querySelector('.deck-mute');
    const scrub = board.querySelector('.deck-scrub');
    const stamp = board.querySelector('.deck-stamp');
    const durEl = board.querySelector('.deck-dur');
    const phaseEl = board.querySelector('.deck-phase');
    const speedBtns = [...board.querySelectorAll('.deck-speed')];
    const stillBtns = [...board.querySelectorAll('.deck-stills button')];
    const fullBtn = board.querySelector('.deck-full');
    const stage = board.querySelector('.video-stage');
    if (!clip || !deck) continue;

    let rafId = 0;

    const describeTime = (t) => {
      if (!phaseEl || stillBtns.length === 0) return;
      let activeLabel = stillBtns[0].dataset.phase || stillBtns[0].textContent;
      for (const b of stillBtns) {
        if (t >= Number(b.dataset.sec || 0) - 0.15) {
          activeLabel = b.dataset.phase || b.textContent;
        }
      }
      if (phaseEl.textContent !== activeLabel) phaseEl.textContent = activeLabel;
      for (const b of stillBtns) {
        const diff = Math.abs(t - Number(b.dataset.sec || 0));
        b.classList.toggle('selected', diff < 0.35);
      }
    };

    const reflectTime = () => {
      const t = clip.currentTime || 0;
      const d = Number.isFinite(clip.duration) ? clip.duration : 0;
      if (stamp) stamp.textContent = t.toFixed(2);
      if (durEl && d > 0) durEl.textContent = d.toFixed(2) + 's';
      if (scrub) {
        if (d > 0) scrub.max = String(d);
        scrub.value = String(t);
      }
      describeTime(t);
    };

    const syncClock = () => {
      reflectTime();
      if (!clip.paused && !clip.ended) {
        rafId = requestAnimationFrame(syncClock);
      }
    };

    const updatePlayer = () => {
      cancelAnimationFrame(rafId);
      const active = !clip.paused && !clip.ended;
      if (active) rafId = requestAnimationFrame(syncClock);
      if (playBtn) {
        playBtn.textContent = active ? T.pause : clip.ended ? T.replay : T.play;
        playBtn.setAttribute('aria-pressed', String(active));
      }
      reflectTime();
    };

    const togglePlay = () => {
      if (clip.paused || clip.ended) {
        clip.play().catch(() => { clip.controls = true; });
      } else {
        clip.pause();
      }
      updatePlayer();
    };

    if (playBtn) playBtn.addEventListener('click', togglePlay);
    clip.addEventListener('click', togglePlay);

    if (muteBtn) {
      const syncMute = () => {
        muteBtn.textContent = clip.muted ? T.unmute : T.mute;
        muteBtn.setAttribute('aria-pressed', String(clip.muted));
      };
      muteBtn.addEventListener('click', () => { clip.muted = !clip.muted; });
      clip.addEventListener('volumechange', syncMute);
      syncMute();

      // Handle both the play button and keyframe jumps, leaving silent decks independent.
      clip.addEventListener('play', () => {
        if (clip.paused) return;
        if (activeAudioClip && activeAudioClip !== clip) activeAudioClip.pause();
        activeAudioClip = clip;
      });
    }

    if (scrub) {
      scrub.addEventListener('input', () => {
        clip.pause();
        clip.currentTime = Number(scrub.value);
        reflectTime();
      });
    }

    for (const b of speedBtns) {
      b.addEventListener('click', () => {
        const rate = Number(b.dataset.rate || 1);
        clip.playbackRate = rate;
        for (const other of speedBtns) {
          other.setAttribute('aria-pressed', String(other === b));
        }
      });
    }

    for (const b of stillBtns) {
      b.addEventListener('click', () => {
        clip.currentTime = Number(b.dataset.sec || 0);
        if (clip.paused) {
          clip.play().catch(() => {});
        }
        updatePlayer();
      });
    }

    if (fullBtn && stage) {
      fullBtn.hidden = !(document.fullscreenEnabled || clip.webkitEnterFullscreen);
      fullBtn.addEventListener('click', () => {
        if (document.fullscreenElement) document.exitFullscreen();
        else if (document.fullscreenEnabled) stage.requestFullscreen().catch(() => {});
        else if (clip.webkitEnterFullscreen) clip.webkitEnterFullscreen();
      });
      document.addEventListener('fullscreenchange', () => {
        fullBtn.textContent = document.fullscreenElement === stage ? T.exitFullscreen : T.fullscreen;
      });
    }

    for (const ev of ['loadedmetadata', 'timeupdate', 'seeked', 'play', 'pause', 'ended']) {
      clip.addEventListener(ev, updatePlayer);
    }
    clip.controls = false;
    if (playBtn) playBtn.textContent = T.play;
    reflectTime();
  }

  // 3. Frame-series interactive tab switcher
  for (const series of document.querySelectorAll('.frame-series')) {
    const panels = [...series.querySelectorAll('[data-frame]')];
    if (panels.length === 0) continue;
    const bar = document.createElement('div');
    bar.className = 'frame-switch';
    bar.setAttribute('role', 'group');
    const title = document.createElement('span');
    title.textContent = series.getAttribute('aria-label') || T.switchView;
    bar.append(title);

    const buttons = panels.map((panel, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = panel.dataset.frame;
      b.addEventListener('click', () => choose(i));
      bar.append(b);
      return b;
    });

    function choose(idx) {
      panels.forEach((p, i) => {
        p.hidden = i !== idx;
        buttons[i].setAttribute('aria-pressed', String(i === idx));
      });
    }

    series.prepend(bar);
    const initial = Math.max(0, panels.findIndex((p) => p.hasAttribute('data-selected')));
    choose(initial);
  }

  // 4. Catalog & Ctrl+K full-text search
  const finder = byId('finder');
  const key = byId('findKey');
  const results = byId('findResults');
  const matches = byId('findMatches');
  if (finder && key && results) {
    const compact = (s) => s.replace(/\s+/g, ' ').trim();
    const entries = [];
    for (const sec of document.querySelectorAll('main section[id]')) {
      const numBadge = compact(sec.querySelector('.num span')?.textContent || '');
      let active = null;
      for (const node of sec.querySelectorAll('h2, h3, details.source, p, li, figcaption')) {
        if (node.matches('h2, h3, details.source')) {
          const isMain = node.tagName === 'H2';
          const isSrc = node.matches('details.source');
          const dest = isMain ? sec.id : (node.id || sec.id);
          const title = compact(isSrc ? (node.querySelector('summary')?.textContent || '') : node.textContent);
          const entry = {
            title,
            n: numBadge,
            dest,
            main: isMain,
            source: isSrc,
            shell: isSrc && node.classList.contains('shell'),
            body: [],
          };
          if (isSrc) {
            entry.body.push(compact(node.textContent));
          } else {
            active = entry;
          }
          entries.push(entry);
        } else if (active && !node.closest('details.source')) {
          active.body.push(compact(node.textContent));
        }
      }
    }
    for (const e of entries) {
      e.copy = e.body.join(' ');
      e.search = (e.title + ' ' + e.copy).toLowerCase();
    }

    const showMatches = () => {
      const q = key.value.trim().toLowerCase();
      const terms = q ? q.split(/\s+/) : [];
      const list = q
        ? entries.filter((e) => terms.every((t) => e.search.includes(t)))
            .sort((a, b) => Number(b.title.toLowerCase().includes(q)) - Number(a.title.toLowerCase().includes(q)))
        : entries.filter((e) => !e.source);
      results.replaceChildren();
      if (matches) {
        matches.textContent = q
          ? (list.length ? T.matchCount(list.length) : T.noMatches)
          : T.sectionCount(list.length);
      }
      const snippetLead = IS_EN ? 36 : 24;
      const snippetLen = IS_EN ? 140 : 104;
      for (const e of list) {
        const a = document.createElement('a');
        a.href = '#' + e.dest;
        a.className = e.main ? 'major' : 'minor';
        const titleEl = document.createElement('span');
        const srcTag = e.source ? (e.shell ? '[PS1] ' : '[C++] ') : '';
        titleEl.textContent = (e.n ? e.n + ' · ' : '') + srcTag + e.title;
        a.append(titleEl);
        if (q && e.copy) {
          const pos = e.copy.toLowerCase().indexOf(terms[0]);
          const from = Math.max(0, pos - snippetLead);
          const small = document.createElement('small');
          small.textContent =
            (from ? '…' : '') +
            e.copy.slice(from, from + snippetLen) +
            (from + snippetLen < e.copy.length ? '…' : '');
          a.append(small);
        }
        a.addEventListener('click', (ev) => {
          ev.preventDefault();
          finder.close();
          const dest = byId(e.dest);
          if (dest) {
            if (e.source && dest.tagName === 'DETAILS') dest.open = true;
            history.replaceState(null, '', '#' + e.dest);
            dest.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }
        });
        results.append(a);
      }
    };

    const openFinder = (focusSearch) => {
      if (document.querySelector('dialog[open]')) return;
      key.value = '';
      showMatches();
      finder.showModal();
      if (focusSearch) key.focus();
      else byId('findClose')?.focus();
    };

    const catBtn = byId('catalogOpen');
    const findBtn = byId('findOpen');
    const closeBtn = byId('findClose');
    if (catBtn) catBtn.onclick = () => openFinder(false);
    if (findBtn) findBtn.onclick = () => openFinder(true);
    if (closeBtn) closeBtn.onclick = () => finder.close();
    finder.addEventListener('click', (e) => { if (e.target === finder) finder.close(); });
    key.addEventListener('input', showMatches);
    key.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.isComposing) {
        e.preventDefault();
        results.querySelector('a')?.click();
      }
    });
    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (finder.open) key.focus();
        else openFinder(true);
      }
    });
  }

  // 5. Highlight active top-nav chapter on scroll
  const navLinks = [...document.querySelectorAll('nav.top-nav a[href^="#"]')];
  if (navLinks.length > 0 && 'IntersectionObserver' in window) {
    const map = new Map(navLinks.map((a) => [a.getAttribute('href').slice(1), a]));
    const io = new IntersectionObserver((items) => {
      for (const item of items) {
        if (item.isIntersecting) {
          navLinks.forEach((l) => l.removeAttribute('aria-current'));
          const hit = map.get(item.target.id);
          if (hit) hit.setAttribute('aria-current', 'location');
        }
      }
    }, { rootMargin: '-25% 0px -65% 0px' });
    for (const id of map.keys()) {
      const sec = byId(id);
      if (sec) io.observe(sec);
    }
  }
})();
