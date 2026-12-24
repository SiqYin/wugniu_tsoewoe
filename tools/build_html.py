# -*- coding: utf-8 -*-
"""build_html.py —— 由模板 + 資料生成 index.html

前端用 fetch 載入的資料檔：
  data/dict.json      chars（繁字→[[音節,音標,註記],...]）/ s2t（簡→繁）/ pos（音節→韻圖位置）
  data/defaults.json  逐字預設音（多音字取哪一個）
  data/words.json     詞組既定讀音候選（已按與逐字預設的一致度排序）
  data/lexicon.json   分詞詞表（只收吳語詞）
  data/meta.json      統計與版本戳
  data/ipa_wupin.csv  四種參考方言的 IPA → 學堂式吳拼對照表
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")


# ============================================================ CSS
CSS = r"""
/* ============================================================
   Material You (M3 Expressive) theme — 與字音查詢站同一套設計
   ============================================================ */
:root{
  --md-primary:#2d5f8b;
  --md-on-primary:#ffffff;
  --md-primary-container:#d3e4ff;
  --md-on-primary-container:#001d36;
  --md-secondary:#516070;
  --md-on-secondary:#ffffff;
  --md-secondary-container:#d5e3f6;
  --md-on-secondary-container:#0e1c2a;
  --md-tertiary:#8a5a2b;
  --md-on-tertiary:#ffffff;
  --md-tertiary-container:#ffdcb7;
  --md-on-tertiary-container:#2e1500;
  --md-surface:#f6f8fd;
  --md-surface-container-lowest:#ffffff;
  --md-surface-container-low:#f0f3fa;
  --md-surface-container:#e9edf5;
  --md-surface-container-high:#e3e7ef;
  --md-on-surface:#191c20;
  --md-on-surface-variant:#42474e;
  --md-outline:#72777f;
  --md-outline-variant:#c2c7cf;
  --md-error:#b3261e;
  --md-error-container:#ffdad6;
  --md-on-error-container:#410002;
  --ease-spring:cubic-bezier(.34,1.36,.64,1);
  --ease-emphasized:cubic-bezier(.2,0,0,1);
  --ease-soft:cubic-bezier(.4,0,.2,1);
  --shadow-1:0 1px 2px rgba(16,32,54,.10), 0 1px 3px 1px rgba(16,32,54,.05);
  --shadow-2:0 2px 6px 2px rgba(16,32,54,.08), 0 1px 2px rgba(16,32,54,.08);
  --shadow-3:0 10px 30px rgba(16,32,54,.12), 0 2px 6px rgba(16,32,54,.05);
  /* 舊變數名全部指向新色調，保持相容 */
  --ink:#191c20; --ink2:#42474e; --ink3:#6b717a;
  --line:#c2c7cf; --line2:#e1e5ec;
  --bg:#f6f8fd; --card:#ffffff;
  --yin:#e8f1fc; --yinb:#2d5f8b;
  --sys:#2d5f8b; --sys2:#264f77;
  --warn:#b3261e; --warnbg:#ffdad6;
  --multi:#2d5f8b; --multibg:#d3e4ff;
  --miss:#b3261e; --missbg:#ffdad6;
  --ok:#1e6b45; --okbg:#dff3e7;
  --sel:#2d5f8b; --selbg:#e7f0fd; --selbg2:#edf4fe; --selbg3:#f5f9ff;
  --segbar:#1c3a5a; --segbar-hi:#2d5f8b;
  --wk:"LXGW WenKai","LXGW WenKai Fallback","SimSun-ExtB","MingLiU-ExtB","MiSans L3","I.Ming","HanaMinB","BabelStone Han","Songti SC","Source Han Serif SC","Noto Serif CJK SC",Georgia,"SimSun",serif;
  --ui:"LXGW WenKai","LXGW WenKai Fallback","SimSun-ExtB","MingLiU-ExtB","MiSans L3","I.Ming","HanaMinB","BabelStone Han",system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
  --ipa:"LXGW WenKai","LXGW WenKai Fallback","SimSun-ExtB","MingLiU-ExtB","Times New Roman","Noto Serif",serif;
  --mono:"LXGW WenKai","LXGW WenKai Fallback","SimSun-ExtB","MingLiU-ExtB","SFMono-Regular",Consolas,"Courier New",monospace;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
html,body{height:auto;min-height:100%}
body{
  margin:0;color:var(--md-on-surface);
  font-family:var(--wk);
  font-size:15px;line-height:1.65;
  background:
    radial-gradient(1100px 620px at 6% -14%, rgba(160,202,253,.55), transparent 62%),
    var(--md-surface);
  background-attachment:fixed;
  -webkit-tap-highlight-color:transparent;
  display:flex;flex-direction:column;min-height:100vh;
  overflow-x:hidden;
}
button,input,select,textarea{font-family:inherit;font-size:100%;}
button{-webkit-appearance:none;appearance:none;}
a{color:var(--md-primary);}
::selection{background:var(--md-primary-container);color:var(--md-on-primary-container);}
:focus-visible{outline:3px solid rgba(45,95,139,.50);outline-offset:2px;}

.wrap{flex:1;max-width:1000px;margin:0 auto;padding:14px 22px 56px;width:100%}

/* ───── Header ───── */
header.top{
  display:grid;
  grid-template-columns:minmax(0,1fr) auto;
  grid-template-areas:"phon lang" "title title" "sub sub" "sync sync";
  align-items:center;
  gap:8px 20px;
  padding:14px 2px 22px;
}
h1{grid-area:title;margin:0;color:var(--md-on-surface);
  font-size:clamp(1.75rem,3.3vw,2.2rem);line-height:1.2;letter-spacing:.05em;font-weight:700;
  white-space:nowrap;}
.sub{
  grid-area:sub;justify-self:start;
  display:inline-flex;flex-wrap:wrap;align-items:center;margin:0;padding:5px 16px;
  border-radius:22px;background:var(--md-secondary-container);
  color:var(--md-on-secondary-container);
  font-size:.86rem;line-height:1.55;letter-spacing:.02em;max-width:100%;
  min-height:calc(1.55em * 2 + 10px);
  text-wrap:balance;
}
.syncbar{
  grid-area:sync;justify-self:start;
  display:inline-flex;align-items:center;gap:8px;margin:2px 0 0;
  padding:6px 14px;border-radius:999px;font-size:.8rem;font-weight:600;
  background:var(--md-surface-container-low);
  border:1px solid rgba(194,199,207,.4);
  color:var(--md-on-surface-variant);
}
.syncbar.ok{background:#e3f3ea;border-color:rgba(30,107,69,.22);color:#1e6b45;}
.syncbar.warn{background:var(--md-tertiary-container);border-color:rgba(138,90,43,.22);color:var(--md-on-tertiary-container);}
.syncbar .dot{width:8px;height:8px;border-radius:50%;background:currentColor;flex-shrink:0;
  box-shadow:0 0 0 4px rgba(45,95,139,.12);}

/* ───── Language segmented control (sliding bubble) ───── */
.lang-switcher{grid-area:lang;justify-self:end;align-self:center;position:relative;z-index:100;}
.lang-btn{display:none;}
.lang-menu{
  position:relative;display:flex;align-items:center;gap:2px;padding:5px;
  border-radius:999px;background:var(--md-surface-container-high);
  box-shadow:inset 0 1px 2px rgba(16,32,54,.07), var(--shadow-1);
}
.lang-bubble{
  position:absolute;top:5px;bottom:5px;left:0;width:0;border-radius:999px;
  background:var(--md-primary);box-shadow:0 2px 8px rgba(45,95,139,.35);
  transform:translateX(0);
  transition:transform .52s var(--ease-spring), width .52s var(--ease-spring);
  will-change:transform,width;pointer-events:none;z-index:0;
}
.lang-menu.no-anim .lang-bubble{transition:none!important;}
.lang-menu-item{
  position:relative;z-index:1;border:0;background:transparent;padding:9px 18px;
  border-radius:999px;color:var(--md-on-surface-variant);
  font-size:.92rem;font-weight:700;letter-spacing:.03em;white-space:nowrap;
  cursor:pointer;overflow:hidden;
  transition:color .34s var(--ease-soft), transform .2s var(--ease-spring);
}
.lang-menu-item:hover{color:var(--md-on-surface);}
.lang-menu-item.active,.lang-menu-item.cur{color:var(--md-on-primary);}
.lang-menu-item:active{transform:scale(.95);}

section{margin:16px 0;}
h2{
  display:flex;align-items:center;gap:10px;
  color:var(--md-on-surface);font-size:1.18rem;margin:22px 0 10px;
  letter-spacing:.03em;font-weight:700;
}
h2::before{
  content:"";width:9px;height:9px;border-radius:50%;flex:none;
  background:var(--md-primary);box-shadow:0 0 0 4px rgba(45,95,139,.14);
}
.card{
  position:relative;background:var(--md-surface-container-lowest);
  border:1px solid rgba(194,199,207,.36);
  border-radius:28px;padding:20px;
  box-shadow:0 10px 30px rgba(27,52,84,.08), 0 1px 3px rgba(27,52,84,.05);
}

/* ───── Dialect chips (sliding bubble) ───── */
.dialects{
  position:relative;display:grid;grid-template-columns:auto repeat(5,minmax(0,1fr));
  align-items:center;gap:4px 6px;
  margin:0 0 12px;padding:8px 10px;
  background:var(--md-surface-container-lowest);
  border:1px solid rgba(194,199,207,.36);
  border-radius:22px;box-shadow:var(--shadow-1);
}
.dialects .dl-label{font-size:.8rem;font-weight:700;color:var(--md-on-surface-variant);margin:0 6px 0 2px;white-space:nowrap;}
.dl-btn{
  position:relative;z-index:1;font-family:inherit;font-size:.82rem;font-weight:700;
  color:var(--md-on-surface-variant);background:transparent;border:0;
  border-radius:999px;height:36px;padding:0 10px;
  display:inline-flex;align-items:center;justify-content:center;
  cursor:pointer;white-space:nowrap;overflow:hidden;
  transition:color .3s var(--ease-soft), transform .2s var(--ease-spring);
}
.dl-btn:hover{color:var(--md-on-surface);}
.dl-btn.on{color:var(--md-on-primary);}
.dl-btn:active{transform:scale(.95);}
.dl-bubble{
  position:absolute;top:0;left:0;width:0;height:0;border-radius:999px;z-index:0;
  background:var(--md-primary);box-shadow:0 2px 8px rgba(45,95,139,.30);
  transition:transform .48s var(--ease-spring), width .48s var(--ease-spring), height .35s var(--ease-soft), opacity .2s;
  pointer-events:none;
}
.dl-bubble.no-anim{transition:none!important;}

/* ───── Mode / output segmented pills ───── */
.modes{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0 0 12px;}
.seg-group{
  position:relative;display:inline-flex;align-items:center;gap:2px;padding:4px;
  border-radius:999px;background:var(--md-surface-container-high);
  box-shadow:inset 0 1px 2px rgba(16,32,54,.07), var(--shadow-1);
}
.seg-bubble{
  position:absolute;top:4px;left:0;height:calc(100% - 8px);width:0;border-radius:999px;z-index:0;
  background:var(--md-primary);box-shadow:0 2px 8px rgba(45,95,139,.28);
  transition:transform .46s var(--ease-spring), width .46s var(--ease-spring);
  pointer-events:none;
}
.seg-group.no-anim .seg-bubble{transition:none!important;}
.mode-btn{
  position:relative;z-index:1;font-family:inherit;font-size:.88rem;font-weight:700;
  color:var(--md-on-surface-variant);background:transparent;border:0;
  border-radius:999px;height:34px;padding:0 16px;
  display:inline-flex;align-items:center;justify-content:center;
  cursor:pointer;white-space:nowrap;overflow:hidden;
  transition:color .3s var(--ease-soft), opacity .25s, transform .2s var(--ease-spring), box-shadow .25s, background .3s;
}
.mode-btn:hover{color:var(--md-on-surface);}
.mode-btn.on{color:var(--md-on-primary);}
.mode-btn[hidden],.seg-group[hidden]{display:none;}
.mode-btn:active{transform:scale(.96);}
.mode-btn.disabled,.dl-btn.disabled{opacity:.38;cursor:not-allowed;}
.mode-btn.disabled:hover{color:var(--md-on-surface-variant);}
.modes .sep{display:none;}
.mode-btn.huhe{
  display:inline-flex;align-items:center;gap:5px;
  background:var(--md-secondary-container);color:var(--md-on-secondary-container);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.35);
}
.mode-btn.huhe:hover{color:var(--md-on-secondary-container);box-shadow:var(--shadow-2);transform:translateY(-1px);}
.mode-btn.huhe #huheCur{font-weight:700;color:var(--md-primary);font-size:.85em;}
.mode-btn.huhe.on{background:var(--md-primary-container);color:var(--md-on-primary-container);box-shadow:var(--shadow-1);}
.mode-btn.huhe.on #huheCur{color:var(--md-on-primary-container);}
.huhe-menu{
  position:absolute;top:calc(100% + 6px);left:0;z-index:120;min-width:190px;
  padding:6px;background:var(--md-surface-container-lowest);
  border:1px solid rgba(194,199,207,.42);border-radius:18px;
  box-shadow:0 12px 34px rgba(16,32,54,.18);
  opacity:0;visibility:hidden;pointer-events:none;transform:translateY(-6px) scale(.97);
  transform-origin:top left;
  transition:opacity .2s var(--ease-soft),transform .26s var(--ease-spring),visibility .2s;
}
.huhe-menu.on{opacity:1;visibility:visible;pointer-events:auto;transform:none;}
.huhe-menu button{
  display:block;width:100%;text-align:left;font-family:inherit;font-size:.86rem;font-weight:600;
  padding:9px 14px;background:none;border:0;border-radius:999px;cursor:pointer;color:var(--md-on-surface);
  transition:background .2s var(--ease-soft);
}
.huhe-menu button:hover{background:var(--md-surface-container-low);}
.huhe-menu button.on{background:var(--md-primary-container);color:var(--md-on-primary-container);}

/* ───── Input card ───── */
textarea#src{
  width:100%;min-height:132px;resize:vertical;font-family:inherit;font-size:1.05rem;
  line-height:1.85;padding:14px 18px;color:var(--md-on-surface);
  background:var(--md-surface-container-high);border:2px solid transparent;
  border-radius:22px;outline:none;
  transition:background .25s var(--ease-soft), border-color .25s var(--ease-soft), box-shadow .25s var(--ease-soft);
}
textarea#src:focus{background:#ffffff;border-color:var(--md-primary);box-shadow:0 0 0 4px rgba(45,95,139,.13);}
textarea#src::placeholder{color:var(--md-on-surface-variant);opacity:.68;}
#segview{
  display:none;min-height:132px;font-size:1.06rem;line-height:2.1;padding:14px 18px;
  background:var(--md-surface-container-low);border:2px solid var(--md-primary);
  border-radius:22px;word-break:break-word;box-shadow:0 0 0 4px rgba(45,95,139,.10);
}
#segview.on{display:block;animation:view-in .3s var(--ease-soft) both;}
#segview .seg{display:inline-block;padding:0 1px;border-radius:4px;position:relative;}
#segview .sepmark{
  display:inline-block;color:var(--segbar);font-weight:700;cursor:grab;
  padding:0 2px;border-radius:4px;user-select:none;
  transition:background .12s,color .12s;font-size:15px;position:relative;touch-action:none;
}
#segview .sepmark:hover{background:var(--md-primary);color:#fff;}
#segview .sepmark.dragging{background:var(--segbar);color:#fff;cursor:grabbing;opacity:.55;}
#segview .sepmark.dropzone{background:var(--md-primary);color:#fff;box-shadow:0 0 0 2px rgba(45,95,139,.35);}
#segview .gap{display:inline-block;width:7px;position:relative;vertical-align:middle;cursor:pointer;height:1.2em;}
#segview .gap::after{
  content:"|";position:absolute;left:50%;top:-1px;transform:translateX(-50%);
  color:var(--segbar);opacity:0;font-weight:700;font-size:15px;
  transition:opacity .12s;pointer-events:none;white-space:nowrap;
}
#segview .gap:hover::after{opacity:.45;}
#segview .gap:hover{background:rgba(45,95,139,.07);border-radius:4px;}

.actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:14px;}
.go{
  position:relative;overflow:hidden;font-family:inherit;font-size:1rem;font-weight:700;
  color:#fff;background:var(--md-primary);border:0;border-radius:999px;
  padding:12px 30px;min-width:110px;cursor:pointer;letter-spacing:.08em;
  box-shadow:0 2px 9px rgba(45,95,139,.30);
  transition:background .22s var(--ease-soft), transform .2s var(--ease-spring), box-shadow .25s var(--ease-soft);
}
.go:hover{background:#264f77;transform:translateY(-1px);box-shadow:0 4px 14px rgba(45,95,139,.36);}
.go:active{transform:scale(.96);}
.ghost{
  position:relative;overflow:hidden;font-family:inherit;font-size:.9rem;font-weight:700;
  color:var(--md-on-secondary-container);background:var(--md-secondary-container);
  border:0;border-radius:999px;padding:10px 22px;cursor:pointer;
  transition:box-shadow .25s var(--ease-soft), transform .2s var(--ease-spring);
}
.ghost:hover{box-shadow:var(--shadow-2);transform:translateY(-1px);}
.ghost:active{transform:scale(.96);}
.hint{color:var(--md-on-surface-variant);font-size:.8rem;line-height:1.6;}

/* ───── Output ───── */
#out{display:none;}
#out.on{display:block;}
.sent{margin:0 0 20px;padding:0 0 16px;border-bottom:1px dashed rgba(114,119,127,.28);position:relative;}
.sent:last-child{border-bottom:0;margin-bottom:0;padding-bottom:0;}
.sent .sentcopy{
  position:absolute;top:0;right:0;font-family:inherit;font-size:.72rem;font-weight:700;
  color:var(--md-on-surface-variant);background:var(--md-surface-container-low);
  border:1px solid rgba(194,199,207,.4);border-radius:999px;padding:3px 11px;
  cursor:pointer;opacity:0;transition:opacity .18s, background .2s, color .2s;
}
.sent:hover .sentcopy{opacity:1;}
.sent .sentcopy:hover{background:var(--md-primary-container);color:var(--md-on-primary-container);}
.sent .sentcopy.done{background:#dff3e7;color:#1e6b45;border-color:transparent;opacity:1;}
.outbar{
  display:flex;gap:10px;justify-content:space-between;align-items:center;
  margin-top:16px;padding-top:14px;border-top:1px solid var(--md-surface-container-high);flex-wrap:wrap;
}
.outbar .ob-left,.outbar .ob-right{display:flex;gap:8px;flex-wrap:wrap;}
.outbar button{
  position:relative;overflow:hidden;font-family:inherit;font-size:.84rem;font-weight:700;
  border-radius:999px;padding:9px 18px;cursor:pointer;
  border:1px solid rgba(194,199,207,.4);background:var(--md-surface-container-low);color:var(--md-on-surface);
  transition:background .25s var(--ease-soft), color .25s var(--ease-soft), transform .2s var(--ease-spring), box-shadow .25s;
}
.outbar button:hover{background:var(--md-primary-container);color:var(--md-on-primary-container);border-color:transparent;transform:translateY(-1px);box-shadow:var(--shadow-2);}
.outbar .primary{background:var(--md-primary);border-color:transparent;color:#fff;box-shadow:0 2px 9px rgba(45,95,139,.28);}
.outbar .primary:hover{background:#264f77;color:#fff;}
.outbar button.done{background:#dff3e7;color:#1e6b45;border-color:transparent;}
.sent .no{
  display:inline-flex;align-items:center;justify-content:center;
  min-width:24px;height:24px;padding:0 8px;margin-right:8px;vertical-align:2px;
  border-radius:999px;background:var(--md-secondary-container);color:var(--md-on-secondary-container);
  font-size:.72rem;font-weight:700;
}
.hanline{font-size:1.6rem;line-height:2.0;letter-spacing:.04em;word-break:break-word;}
.pyline{font-size:1.06rem;line-height:2.0;color:var(--md-primary);letter-spacing:.02em;word-break:break-word;margin-top:2px;}
.pyline.plain{font-size:1.18rem;}

.tok{display:inline-block;position:relative;cursor:pointer;border-radius:8px;padding:0 2px;
  transition:background .15s, color .15s;white-space:pre;}
.tok:hover{background:var(--md-primary-container);}
.tok.var{color:var(--md-primary);}
.tok.var::after{content:"";position:absolute;left:2px;right:2px;bottom:-1px;height:2px;
  background:var(--md-primary);border-radius:1px;opacity:.65;}
.tok.unk{color:var(--md-error);}
.tok.unk::after{content:"";position:absolute;left:2px;right:2px;bottom:-1px;height:2px;
  background:var(--md-error);border-radius:1px;opacity:.55;}
.tok.miss{color:var(--md-error);}
.tok.miss::after{content:"";position:absolute;left:2px;right:2px;bottom:-1px;height:2px;
  background:var(--md-error);border-radius:1px;opacity:.55;}
.tok.picked{background:var(--md-primary-container);box-shadow:inset 0 0 0 1px var(--md-primary);}
.tokword{display:inline-block;margin-right:.34em;}
.pyline.paired .tokword{vertical-align:top;margin-bottom:.55em;line-height:1.55;}
.pyline.paired .tok{display:inline-grid;vertical-align:top;text-align:center;}
.pyline.paired .wupin{color:var(--md-on-surface);font-size:.94em;}
.pyline.paired .miss .wupin{color:inherit;}
.pyline .unmapped{color:var(--md-on-surface-variant);}
.pyline .ipa{font-family:var(--ipa);}
.punct-tok{color:var(--md-on-surface-variant);cursor:default;white-space:pre;}
.punct-tok:hover{background:none;}

/* ───── Word choice popup ───── */
#pop{
  display:none;position:fixed;z-index:300;background:var(--md-surface-container-lowest);
  border:1px solid rgba(194,199,207,.42);border-radius:22px;
  box-shadow:0 18px 46px rgba(16,32,54,.22);max-width:min(92vw,470px);overflow:hidden;
}
#pop.on{display:block;animation:pop-in .22s var(--ease-spring) both;}
#pop .ph{
  padding:12px 16px;background:var(--md-surface-container-low);
  border-bottom:1px solid var(--md-surface-container-high);
  display:flex;align-items:center;gap:8px;flex-wrap:wrap;
}
#pop .ph b{font-size:1.25rem;color:var(--md-primary);}
#pop .ph .alt{font-size:.78rem;color:var(--md-on-surface-variant);}
#pop .ph .close{
  margin-left:auto;cursor:pointer;color:var(--md-on-surface-variant);font-size:18px;
  line-height:1;padding:4px 9px;border-radius:999px;
  transition:background .2s, color .2s;
}
#pop .ph .close:hover{background:var(--md-error-container);color:var(--md-on-error-container);}
#pop .pb{max-height:min(60vh,430px);overflow:auto;padding:8px;}
#pop .row{
  display:flex;gap:10px;padding:9px 12px;cursor:pointer;align-items:baseline;
  border-left:3px solid transparent;flex-wrap:wrap;border-radius:14px;
  transition:background .18s var(--ease-soft),border-color .18s var(--ease-soft);
}
#pop .row:hover{background:var(--md-surface-container-low);}
#pop .row.sel{background:var(--md-primary-container);border-left-color:var(--md-primary);}
#pop .row .syl{font-size:1.05rem;color:var(--md-primary);font-weight:700;min-width:76px;}
#pop .row .ipa{color:var(--md-on-surface-variant);font-size:.9rem;min-width:92px;}
#pop .row .pos{
  font-size:.78rem;color:var(--md-on-secondary-container);background:var(--md-secondary-container);
  border-radius:999px;padding:2px 9px;white-space:nowrap;
}
#pop .row .note{font-size:.78rem;color:var(--md-on-surface-variant);flex-basis:100%;}
#pop .row .chtag{font-size:.78rem;color:var(--md-primary);flex-basis:100%;}
#pop .noread{padding:16px;color:var(--md-on-surface-variant);font-size:.86rem;}

.notebar{
  margin-top:10px;font-size:.84rem;color:var(--md-on-surface-variant);
  background:var(--md-surface-container-low);border-left:4px solid var(--md-outline-variant);
  padding:9px 14px;border-radius:4px 16px 16px 4px;line-height:1.65;
}
.notebar.warn{background:var(--md-error-container);border-left-color:var(--md-error);color:var(--md-on-error-container);}
.notebar.ok{background:#dff3e7;border-left-color:#2e7d4f;color:#1e6b45;}
.notebar code{background:#fff;border:1px solid var(--md-surface-container-high);
  border-radius:6px;padding:0 5px;color:var(--md-primary);}

.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0;}
.stat{
  background:var(--md-surface-container-lowest);border:1px solid rgba(194,199,207,.36);
  border-radius:16px;padding:8px 14px;font-size:.8rem;color:var(--md-on-surface-variant);
  box-shadow:var(--shadow-1);
}
.stat b{color:var(--md-primary);font-size:1rem;margin-right:4px;}

#rulesBody{overflow-x:auto;-webkit-overflow-scrolling:touch;}
table.rules{border-collapse:separate;border-spacing:0;width:100%;font-size:.86rem;margin-top:6px;}
table.rules th,table.rules td{border-bottom:1px solid var(--md-surface-container-high);
  padding:9px 12px;text-align:left;vertical-align:top;}
table.rules th{background:var(--md-primary-container);color:var(--md-on-primary-container);font-weight:700;white-space:nowrap;}
table.rules th:first-child{border-radius:14px 0 0 14px;}
table.rules th:last-child{border-radius:0 14px 14px 0;}
table.rules td{border-bottom:1px dashed rgba(114,119,127,.22);}
table.rules td code{color:var(--md-primary);background:var(--md-surface-container-low);border-radius:6px;padding:0 5px;}
table.rules tr:last-child td{border-bottom:0;}

footer{
  margin-top:30px;padding:18px 0 6px;border-top:1px dashed rgba(114,119,127,.25);
  color:var(--md-on-surface-variant);font-size:.8rem;text-align:center;line-height:1.9;
}
footer a{color:var(--md-primary);text-decoration:none;font-weight:600;}
footer a:hover{text-decoration:underline;}

/* ───── Confirm dialog ───── */
#cfm{
  position:fixed;inset:0;z-index:400;background:rgba(25,28,32,.45);
  backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);
  display:flex;align-items:center;justify-content:center;padding:16px;
}
#cfm .cfm-in{
  background:var(--md-surface-container-lowest);border-radius:28px;
  box-shadow:0 22px 60px rgba(16,32,54,.30);padding:24px;max-width:min(88vw,360px);
  font-size:.92rem;color:var(--md-on-surface);animation:pop-in .26s var(--ease-spring) both;
}
#cfm p{margin:0 0 16px;line-height:1.7;}
#cfm .cfm-btns{display:flex;gap:10px;justify-content:flex-end;}
#cfm button{
  font-family:inherit;font-size:.84rem;font-weight:700;border-radius:999px;
  padding:9px 18px;cursor:pointer;border:0;background:var(--md-surface-container-high);
  color:var(--md-on-surface);
  transition:background .22s var(--ease-soft),color .22s,transform .16s var(--ease-spring);
}
#cfm button:active{transform:scale(.96);}
#cfm button:hover{background:var(--md-surface-container);}
#cfm .cfm-yes{background:var(--md-primary);color:#fff;box-shadow:0 2px 9px rgba(45,95,139,.28);}
#cfm .cfm-yes:hover{background:#264f77;color:#fff;}

/* ───── Ripple & keyframes ───── */
.ripple-ink{
  position:absolute;border-radius:50%;background:currentColor;opacity:.24;
  transform:scale(0);pointer-events:none;
  animation:ripple-out .62s var(--ease-emphasized) forwards;
}
@keyframes ripple-out{to{transform:scale(1);opacity:0;}}
@keyframes pop-in{from{opacity:0;transform:translateY(8px) scale(.96);}to{opacity:1;transform:none;}}
@keyframes view-in{from{opacity:0;transform:translateY(5px);}to{opacity:1;transform:none;}}

.phon-btn{
  grid-area:phon;justify-self:start;align-self:center;position:relative;overflow:hidden;
  display:inline-flex;align-items:center;gap:5px;font-family:inherit;font-size:.8rem;font-weight:700;
  padding:5px 14px;border:0;border-radius:999px;max-width:100%;
  background:var(--md-secondary-container);color:var(--md-on-secondary-container);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.4), var(--shadow-1);cursor:pointer;
  transition:background .25s var(--ease-soft),color .25s var(--ease-soft),transform .2s var(--ease-spring),box-shadow .25s;
}
.phon-btn::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--md-primary);flex:none;box-shadow:0 0 0 3px rgba(45,95,139,.14);}
.phon-btn:hover{background:var(--md-primary-container);color:var(--md-on-primary-container);transform:translateY(-1px);box-shadow:var(--shadow-2);}
.phon-btn:active{transform:scale(.96);}

.phon-overlay{
  position:fixed;inset:0;z-index:500;display:flex;align-items:flex-start;justify-content:center;
  padding:5vh 16px 48px;overflow-y:auto;background:rgba(25,28,32,.45);
  backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);
  opacity:0;visibility:hidden;pointer-events:none;
  transition:opacity .25s var(--ease-soft),visibility .25s;
}
.phon-overlay.open{opacity:1;visibility:visible;pointer-events:auto;}
.phon-panel{
  width:100%;max-width:920px;position:relative;background:var(--md-surface-container-lowest);
  border-radius:28px;box-shadow:0 24px 64px rgba(16,32,54,.28);padding:26px 28px 28px;
  transform:translateY(16px) scale(.97);opacity:0;
  transition:transform .34s var(--ease-spring),opacity .28s var(--ease-soft);
}
.phon-overlay.open .phon-panel{transform:none;opacity:1;}
.phon-close{
  position:absolute;top:16px;right:16px;width:40px;height:40px;display:grid;place-items:center;
  background:var(--md-surface-container-high);color:var(--md-on-surface-variant);border:0;
  border-radius:50%;cursor:pointer;font-size:0;line-height:0;overflow:hidden;
  transition:background .22s,color .22s,transform .3s var(--ease-spring);
}
.phon-close::before{content:"×";font-size:20px;line-height:1;font-family:var(--wk);}
.phon-close:hover{background:var(--md-primary);color:var(--md-on-primary);transform:rotate(90deg);}
.phon-panel h2{font-size:1.25rem;color:var(--md-primary);margin:0 0 14px;padding:0 56px 10px 0;border-bottom:1px solid var(--md-surface-container-high);letter-spacing:.02em;font-weight:700;}
.phon-tables{display:flex;flex-direction:column;gap:18px;}
.phon-lead,.phon-para,.phon-desc{font-family:var(--ipa);font-size:.9rem;line-height:1.85;color:var(--md-on-surface);white-space:pre-wrap;margin:0;}
.phon-desc{font-size:.84rem;color:var(--md-on-surface-variant);}
.phon-sec h3{font-size:1rem;font-weight:700;color:var(--md-primary);margin:0 0 8px;letter-spacing:.03em;display:flex;align-items:center;gap:8px;}
.phon-sec h3::before{content:"";width:8px;height:8px;border-radius:50%;flex:none;background:var(--md-primary);box-shadow:0 0 0 3px rgba(45,95,139,.14);}
.phon-scroll{overflow-x:auto;border:1px solid rgba(194,199,207,.36);border-radius:18px;background:var(--md-surface-container-lowest);-webkit-overflow-scrolling:touch;}
.phon-table{width:100%;border-collapse:separate;border-spacing:0;font-family:var(--wk);font-size:.88rem;line-height:1.7;}
.phon-table td{padding:8px 12px;border-bottom:1px solid var(--md-surface-container-high);border-right:1px solid var(--md-surface-container-high);text-align:center;vertical-align:middle;white-space:nowrap;}
.phon-table tr:last-child td{border-bottom:0;}
.phon-table td:last-child{border-right:0;}
.phon-table tr:nth-child(even) td{background:rgba(240,243,250,.55);}
.phon-table.phon-grid td{font-family:var(--ipa);}
.phon-table.phon-tone td:first-child,.phon-table.phon-sandhi td:first-child,.phon-table.phon-diac td:first-child,.phon-table.phon-simp td:first-child{font-weight:700;color:var(--md-primary);}
.phon-table.phon-sandhi td:last-child,.phon-table.phon-diac td:last-child,.phon-table.phon-simp td:last-child{text-align:left;white-space:normal;color:var(--md-on-surface-variant);font-size:.84rem;}
.phon-table.phon-simp td:last-child{color:var(--md-on-surface);}
.phon-table.phon-notes td{border:0;text-align:left;white-space:normal;padding:7px 10px;vertical-align:top;font-size:.86rem;line-height:1.75;}
.phon-table.phon-notes td.phon-num{width:2em;text-align:right;color:var(--md-primary);font-weight:700;white-space:nowrap;padding-right:4px;}
.phon-table.phon-notes tr:nth-child(even) td{background:transparent;}
.phon-table.phon-notes tr+tr td{border-top:1px dashed rgba(114,119,127,.2);}

/* ───── Responsive ───── */
@media (max-width:999px){
  header.top{
    grid-template-columns:minmax(0,1fr);
    grid-template-areas:"phon" "title" "sub" "lang" "sync";
    justify-items:center;
    gap:9px;padding:10px 0 20px;text-align:center;
  }
  .phon-btn{justify-self:center;}
  h1{font-size:clamp(1.6rem,4vw,2.1rem);}
  .sub{justify-self:center;font-size:.82rem;min-height:calc(1.55em * 3 + 10px);}
  .lang-switcher{justify-self:center;}
  .syncbar{justify-self:center;}
  .modes{display:grid;grid-template-columns:auto auto;justify-content:center;justify-items:center;gap:10px;}
  .modes .huhe{grid-column:1/-1;}
  .modes.reference [data-seg="mode"]{grid-column:1/-1;}
  .dialects{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;}
  .dialects .dl-label{grid-column:1/-1;text-align:left;margin:2px 4px 0;}
  .dl-btn{height:40px;font-size:.82rem;white-space:normal;line-height:1.25;padding:0 8px;}
  .hint{flex-basis:100%;display:flex;align-items:center;justify-content:center;
    min-height:calc(1.6em * 1);text-align:center;}
  .mode-btn{font-size:.82rem;padding:0 10px;}
}
@media (max-width:760px){
  .modes{grid-template-columns:1fr;}
  .modes.reference{grid-template-columns:auto auto;}
  .modes .huhe{grid-column:auto;}
}
@media (max-width:720px){
  .wrap{padding:8px 14px 44px;}
  header.top{padding:8px 0 18px;gap:8px;}
  h1{font-size:clamp(1.05rem,5.4vw,1.9rem);letter-spacing:.03em;}
  .sub{font-size:.76rem;padding:4px 12px;border-radius:18px;justify-content:center;
    min-height:calc(1.55em * 3 + 8px);}
  .lang-menu-item{padding:8px 16px;font-size:.88rem;}
  .card{padding:16px;border-radius:24px;}
  .phon-btn{font-size:.77rem;padding:7px 13px;}
  .phon-panel{padding:20px 16px 22px;border-radius:24px;}
  .phon-panel h2{font-size:1.1rem;}
  .phon-table{font-size:.82rem;}
  .phon-table td{padding:6px 8px;}
  .phon-lead,.phon-para,.phon-desc{font-size:.84rem;}
  .dialects{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:8px;border-radius:20px;}
  .dl-btn{height:44px;text-align:center;font-size:.82rem;padding:0 6px;white-space:normal;line-height:1.25;}
  .dl-btn:last-child{grid-column:1/-1;}
  .modes{grid-template-columns:1fr;gap:8px;}
  .modes .huhe{grid-column:auto;}
  .modes .seg-group{width:100%;max-width:100%;}
  .modes .mode-btn{flex:1 1 0;min-width:0;height:40px;padding:4px 8px;font-size:.82rem;white-space:normal;line-height:1.2;}
  .modes.reference{grid-template-columns:auto minmax(0,1fr);}
  .modes.reference [data-seg="out"]{width:auto;max-width:24vw;align-self:stretch;}
  .dialect-output .mode-btn,#o-chars{height:auto;min-height:44px;align-self:stretch;padding:5px 4px;text-wrap:balance;overflow-wrap:anywhere;}
  .dialect-output [data-format="both"]{flex-grow:1.45;}
  .dialect-output [data-format="ipa"]{flex-grow:.78;}
  .dialect-output [data-format="wupin"]{flex-grow:1.15;}
  textarea#src,#segview{min-height:120px;font-size:1rem;padding:12px 14px;border-radius:20px;}
  .actions{gap:8px;}
  .go{flex:1;padding:11px 18px;}
  .ghost{padding:10px 18px;}
  .hint{flex-basis:100%;text-align:center;}
  .hanline{font-size:1.32rem;}
  .pyline{font-size:.98rem;}
  .pyline.plain{font-size:1.08rem;}
  table.rules{font-size:.8rem;}
  #pop .pb{max-height:min(56vh,380px);}
  footer{font-size:.76rem;}
}
@media (max-width:610px){
  .sub{min-height:calc(1.55em * 4 + 8px);}
  .hint{min-height:calc(1.6em * 2);}
}
@media (max-width:620px){
  .syncbar{min-height:calc(1.65em * 2 + 14px);}
}
@media (max-width:430px){
  .sub{min-height:calc(1.55em * 5 + 8px);}
}
@media (max-width:380px){
  .wrap{padding:6px 10px 36px;}
  h1{font-size:clamp(.98rem,5.1vw,1.6rem);}
  .lang-menu-item{padding:8px 12px;font-size:.82rem;}
  .mode-btn{font-size:.78rem;padding:0 10px;}
  .dl-btn{font-size:.76rem;}
  .card{padding:14px 12px;border-radius:22px;}
}
@media (max-width:340px){
  .sub{min-height:calc(1.55em * 7 + 8px);}
  .hint{min-height:calc(1.6em * 3);}
}
@media (max-width:330px){
  .syncbar{min-height:calc(1.65em * 3 + 14px);}
}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{
    animation-duration:.001ms !important;
    animation-iteration-count:1 !important;
    transition-duration:.001ms !important;
    scroll-behavior:auto !important;
  }
}

"""


# ============================================================ BODY
BODY = r"""
<div class="wrap">

<header class="top">
  <button type="button" class="phon-btn" id="phonBtn" onclick="openPhon()"><span id="i-phon-text"></span></button>
  <div class="lang-switcher" id="langSwitcher">
    <div class="lang-menu" id="langMenu" role="group">
      <span class="lang-bubble" id="langBubble" aria-hidden="true"></span>
      <button type="button" class="lang-menu-item active" data-lang="wu" onclick="pickLang('wu')">漢語</button>
      <button type="button" class="lang-menu-item" data-lang="en" onclick="pickLang('en')">English</button>
      <button type="button" class="lang-menu-item" data-lang="ja" onclick="pickLang('ja')">日本語</button>
    </div>
  </div>
  <h1 id="i-h1">吳語拼音轉換器</h1>
  <p class="sub" id="i-sub"></p>
  <div class="syncbar" id="syncbar"><span class="dot"></span><span id="syncText"></span></div>
</header>

<section>
  <div class="dialects" id="dialectRow">
    <span class="dl-bubble" id="dlBubble" aria-hidden="true"></span>
    <span class="dl-label" id="i-dialect"></span>
    <button class="dl-btn on" data-dl="suhu" onclick="pickDialect('suhu')" id="d-suhu"></button>
    <button class="dl-btn" data-dl="qingmo" onclick="pickDialect('qingmo')" id="d-qingmo"></button>
    <button class="dl-btn" data-dl="suzhou" onclick="pickDialect('suzhou')" id="d-suzhou"></button>
    <button class="dl-btn" data-dl="shanghai" onclick="pickDialect('shanghai')" id="d-shanghai"></button>
    <button class="dl-btn" data-dl="pingtan" onclick="pickDialect('pingtan')" id="d-pingtan"></button>
  </div>
  <div class="modes">
    <div class="seg-group" data-seg="mode">
      <span class="seg-bubble" aria-hidden="true"></span>
      <button type="button" class="mode-btn on" data-mode="han" onclick="setMode('han')" id="m-han"></button>
      <button type="button" class="mode-btn" data-mode="py" onclick="setMode('py')" id="m-py"></button>
    </div>
    <div class="seg-group" data-seg="out">
      <span class="seg-bubble" aria-hidden="true"></span>
      <button type="button" class="mode-btn on" data-out="tone" onclick="setOut('tone')" id="o-tone"></button>
      <button type="button" class="mode-btn" data-out="rom" onclick="setOut('rom')" id="o-rom"></button>
      <button type="button" class="mode-btn" data-out="chars" onclick="setOut('chars')" id="o-chars" hidden></button>
    </div>
    <div class="seg-group dialect-output" data-seg="format" role="group" aria-labelledby="o-chars" hidden>
      <span class="seg-bubble" aria-hidden="true"></span>
      <button type="button" class="mode-btn" data-format="both" onclick="setOut('chars','both')"></button>
      <button type="button" class="mode-btn" data-format="ipa" onclick="setOut('chars','ipa')"></button>
      <button type="button" class="mode-btn" data-format="wupin" onclick="setOut('chars','wupin')"></button>
    </div>
    <button type="button" class="mode-btn huhe" id="h-btn" onclick="toggleHuhe()" aria-haspopup="true">
      <span id="i-huhe">河湖韻處理</span><span id="huheCur"></span> ▾
    </button>
    <div class="huhe-menu" id="huheMenu">
      <button data-huhe="default" onclick="pickHuhe('default')" id="h-default"></button>
      <button data-huhe="hu" onclick="pickHuhe('hu')" id="h-hu"></button>
      <button data-huhe="he" onclick="pickHuhe('he')" id="h-he"></button>
    </div>
  </div>

  <div class="card">
    <textarea id="src" spellcheck="false" autocomplete="off" autocorrect="off"
      autocapitalize="off"></textarea>
    <div id="segview"></div>
    <div class="actions">
      <button class="go" id="btnGo" onclick="doConvert()"></button>
      <button class="ghost" id="btnClear" onclick="doClear()"></button>
      <span class="hint" id="i-hint"></span>
    </div>
    <div class="notebar" id="segHint" style="display:none"></div>
  </div>
</section>

<section id="outSec" style="display:none">
  <h2 id="i-out-title"></h2>
  <div class="card" id="out"></div>
</section>

<section id="rulesSec">
  <h2 id="i-rules-title"></h2>
  <div class="card" id="rulesBody"></div>
</section>

<section id="statsSec" style="display:none">
  <h2 id="i-stats-title"></h2>
  <div class="stats" id="statsBody"></div>
</section>

<footer id="i-footer"></footer>
</div>

<div id="pop">
  <div class="ph"><b id="popCh"></b><span class="alt" id="popAlt"></span>
    <span class="close" onclick="closePop()">×</span></div>
  <div class="pb" id="popBody"></div>
</div>

<div class="phon-overlay" id="phonOverlay" onclick="if(event.target===this)closePhon()">
  <div class="phon-panel">
    <button type="button" class="phon-close" onclick="closePhon()" aria-label="Close">×</button>
    <div id="phonBody"></div>
  </div>
</div>
"""


# ============================================================ JS
JS = r"""
/* ===================================================================
   吳語拼音轉換器 —— 前端
   -------------------------------------------------------------------
   本頁**不推導字音**。所有讀音來自字音站的 DB_suhu.json（經 tools/ 預處理）：
     dict.json     chars（繁字→[[音節,音標,註記],...]）/ s2t / pos
     defaults.json 逐字預設音
     words.json    詞組既定讀音（候選已按與逐字預設的一致度排序）
     lexicon.json  分詞詞表（只收吳語詞，不含普通話詞庫）
   =================================================================== */

var DICT=null, DEFAULTS=null, WORDS=null, LEX=null, META=null, RULES=null;
var LOADED=false;

var mode='han';       // han = 漢字拼音對照, py = 僅拼音
var outMode='tone';   // 蘇滬：tone / rom；參考方言：chars
var readingFormat='both';  // 輸出字音的格式：both / ipa / wupin
var lang='wu';
var huheMode='default';   // default | hu | he —— 河湖韻處理（優先於逐字默認音）
var HUHE=null;            // 湖/河變體對照表
var VARIANTS=null;        // 簡→繁候選組（仿切韻推導器的異體字展開）
var DIALECT='suhu';       // 目前方言：suhu | qingmo | suzhou | shanghai | pingtan
var DLDATA=null;          // 非蘇滬方言的字表 {chars:{字:[[音標,註記],...]}}
var DL_CACHE={};          // 各參考方言快取，避免重複抓取
var WUPIN=null;           // ipa_wupin.csv 的聲母和韻母

/* 使用者選定的讀音：key = 全域字元索引, value = {ci: 繁候選索引, ri: 讀音索引} */
var picks={};
/* 使用者手動分詞：邊界位置集合（位置 i = 「第 i 個字之前切」） */
var seps=null;         // 使用者新增的切分點（Set<int>）
var sepsDeleted=null;  // 使用者刪除的自動切分點（Set<int>）
var lastText='';

/* ============================ 語言 ============================ */
var I18N={
wu:{
  h1:'吳語拼音轉換器',
  lang_name:'吳語',
  suhu_name:'蘇滬混合腔', wu_lang:'吳語',
  sub:'輸入漢字，輸出吳語讀音。五種方言可選：蘇滬混合腔、清末蘇州話、上海話、蘇州話、蘇州評彈音。字音即時取自字音站，本頁不自行推導。',
  m_han:'漢字拼音對照', m_py:'僅拼音',
  o_tone:'輸出帶調拼音', o_rom:'輸出拼音文', o_chars:'輸出字音',
  o_both:'輸出IPA與學堂式拼音', o_ipa:'輸出IPA', o_wupin:'輸出學堂式拼音',
  missing_wupin:'「—」表示對照表暫無對應的學堂式拼音。點擊可查看原 IPA。',
  wupin_error:'無法讀取學堂式拼音對照表，請重新整理頁面。仍可選擇輸出 IPA。',
  dialect:'方言：', phon_btn:'請撳箇搭以瞭解蘇滬混合腔', dl_suhu:'蘇滬混合腔', dl_qingmo:'清末蘇州話',
  dl_suzhou:'蘇州話', dl_shanghai:'上海話', dl_pingtan:'蘇州評彈音',
  dl_note:'五種方言各自獨立轉換，互不混用；此四種參考方言的字音原樣取自字音站。',
  go:'轉換', clear:'清空', copy:'複製結果',
  hint:'支援繁體與簡體；標點與換行會切分句子。',
  out_title:'轉換結果', rules_title:'拼音文規則', stats_title:'資料統計',
  seg_hint:'已自動分詞。拖動小豎槓可移動；右鍵刪除；點字與字之間的淡淡小豎槓可新增分詞。拼音文按這個分詞連寫。',
  sync_loading:'正在讀取字音站資料…',
  sync_ok:'字音資料已就緒',
  sync_stale:'字音站有更新，本頁資料會在下次建置時同步（見 README）',
  sync_fail:'無法讀取字音資料，請檢查網路後重新整理',
  empty:'請先輸入漢字。', nocopy:'沒有可複製的內容。', copied:'已複製。',
  no_read:'下列字在該方言中未收錄（已標紅）：',
  alt_label:'簡體對應：',
  var_hint:'藍色為多音字（或多繁體候選），點擊可選擇其他讀音；紅色為該方言未收的字。',
  note_untone:'無調讀音', note_choosing:'點擊該字可從全部字音中挑選。',
  huhe:'河湖韻處理', huhe_default:'蘇滬混合腔默認', huhe_hu:'全走湖韻', huhe_he:'全走河韻',
  huhe_hint:'湖韻〔uᵝ〕與河韻〔əuᵝ〕是同一個音位的兩個音值變體。此設定優先於逐字默認音。',
  confirm:'確認', cancel:'取消',
  copy_line:'複製', copy_all:'複製全文', copy_py:'複製全部拼音', copy_readings:'複製全部讀音',
  copy_done:'已複製',
  seg_add_q:'在此加分詞？', seg_del_q:'刪除這條分詞？',
  seg_hint2:'拖動小豎槓可移動；右鍵刪除；點字與字之間可加分詞。',
  footer:'字音資料來自 <a href="https://siqyin.github.io/wugniu_zyinzozin/" target="_blank" rel="noopener">吳語字音查詢</a>；韻圖位置標記來自 <a href="https://siqyin.github.io/wugniu_yundu/" target="_blank" rel="noopener">蘇滬混合腔韻圖</a>。本頁不自行推導字音。'
},
en:{
  h1:'Wu Language Romanizer',
  lang_name:'Wu language',
  suhu_name:'common language', wu_lang:'Wu language',
  sub:'Enter Han characters to get their Wu language readings. Five dialects: common language, Late Qing Suzhounese, Shanghainese, Suzhounese, pingtan pronunciation. Readings come from the pronunciation database; nothing is derived here.',
  m_han:'Han + romanization', m_py:'Romanization only',
  o_tone:'With tone numbers', o_rom:'Orthographic romanization', o_chars:'Show readings',
  o_both:'IPA & Xuetang Pinyin', o_ipa:'IPA only', o_wupin:'Xuetang Pinyin only',
  missing_wupin:'“—” means the table has no matching spelling. Click to see the original IPA.',
  wupin_error:'Could not load the Xuetang Pinyin table. Reload the page or select IPA only.',
  dialect:'Dialect: ', phon_btn:'Click to learn about the common language', dl_suhu:'common language', dl_qingmo:'Late Qing Suzhounese',
  dl_suzhou:'Suzhounese', dl_shanghai:'Shanghainese', dl_pingtan:'pingtan pronunciation',
  dl_note:'Each dialect converts independently; the four reference dialects take readings verbatim from the pronunciation site.',
  go:'Convert', clear:'Clear', copy:'Copy result',
  hint:'Traditional and simplified characters both work; punctuation and line breaks split sentences.',
  out_title:'Result', rules_title:'Orthography rules', stats_title:'Data',
  seg_hint:'Segmented automatically (Wu vocabulary only, no Mandarin word list). Click the gold bars to split or merge words; the romanization follows this segmentation.',
  sync_loading:'Loading pronunciation data…',
  sync_ok:'Data ready',
  sync_stale:'Upstream has newer readings; this page syncs on the next build (see README).',
  sync_fail:'Could not load pronunciation data. Check your connection and reload.',
  empty:'Please enter some characters first.', nocopy:'Nothing to copy.', copied:'Copied.',
  no_read:'Not found in this dialect (shown in red):',
  alt_label:'Simplified for: ',
  var_hint:'Blue = multiple readings (or multiple traditional forms); click to choose. Red = not found in this dialect.',
  note_untone:'toneless reading', note_choosing:'Click the character to pick among all readings.',
  huhe:'Hu/He finals', huhe_default:'Common language default', huhe_hu:'All Hu', huhe_he:'All He',
  huhe_hint:'Hu [uᵝ] and He [əuᵝ] are free variants of one phoneme. This overrides per-character defaults.',
  confirm:'Confirm', cancel:'Cancel',
  copy_line:'Copy', copy_all:'Copy all', copy_py:'Copy romanization', copy_readings:'Copy readings',
  copy_done:'Copied',
  seg_add_q:'Add a word break here?', seg_del_q:'Delete this word break?',
  seg_hint2:'Drag a bar to move it, right-click to delete, click between characters to add.',
  footer:'Readings from <a href="https://siqyin.github.io/wugniu_zyinzozin/" target="_blank" rel="noopener">Wu pronunciation lookup</a>; rhyme-chart positions from <a href="https://siqyin.github.io/wugniu_yundu/" target="_blank" rel="noopener">the Su-Hu rhyme chart</a>. Nothing is derived on this page.'
},
ja:{
  h1:'呉越語ローマ字変換器',
  lang_name:'呉越語',
  suhu_name:'共通語', wu_lang:'呉越語',
  sub:'漢字を入力すると呉越語の読みを出力します。方言は五種：共通語・清代末期の蘇州語・上海語・蘇州語・蘇州評弾音。字音は字音サイトのデータによるもので、本ページでは推導しません。',
  m_han:'漢字＋ローマ字', m_py:'ローマ字のみ',
  o_tone:'声調数字つき', o_rom:'正書法ローマ字', o_chars:'字音を表示',
  o_both:'IPAと学堂式ピンイン', o_ipa:'IPAのみ', o_wupin:'学堂式ピンインのみ',
  missing_wupin:'「—」は対応する学堂式ピンインが表にないことを示します。クリックすると元のIPAを確認できます。',
  wupin_error:'学堂式ピンインの対応表を読み込めません。再読み込みするか、IPAのみを選んでください。',
  dialect:'方言：', phon_btn:'共通語について詳しく見る', dl_suhu:'共通語', dl_qingmo:'清代末期の蘇州語',
  dl_suzhou:'蘇州語', dl_shanghai:'上海語', dl_pingtan:'蘇州評弾音',
  dl_note:'五つの方言はそれぞれ独立に変換します。参考方言の字音は字音サイトのままです。',
  go:'変換', clear:'クリア', copy:'結果をコピー',
  hint:'繁体字・簡体字ともに対応。句読点と改行で文を区切ります。',
  out_title:'変換結果', rules_title:'正書法の規則', stats_title:'データ',
  seg_hint:'自動分詞しました（呉語の語彙のみ、普通話の語彙表は不使用）。金色の縦線をクリックすると語を分割・統合できます。',
  sync_loading:'字音データを読み込み中…',
  sync_ok:'データ準備完了',
  sync_stale:'字音サイトに更新があります。次回ビルドで反映されます（README 参照）。',
  sync_fail:'字音データを取得できません。接続を確認して再読み込みしてください。',
  empty:'漢字を入力してください。', nocopy:'コピーする内容がありません。', copied:'コピーしました。',
  no_read:'この方言に未収録の字（赤字）：',
  alt_label:'簡体字：',
  var_hint:'青字は多音字（または複数の繁体字候補）です。クリックで選べます。赤字はこの方言に未収録の字です。',
  note_untone:'声調なしの読み', note_choosing:'文字をクリックすると全ての読みから選べます。',
  huhe:'湖韻／河韻の扱い', huhe_default:'共通語デフォルト', huhe_hu:'全て湖韻', huhe_he:'全て河韻',
  huhe_hint:'湖韻〔uᵝ〕と河韻〔əuᵝ〕は同一音素の自由変異です。この設定は字ごとの既定読みより優先されます。',
  confirm:'確認', cancel:'キャンセル',
  copy_line:'コピー', copy_all:'全文コピー', copy_py:'ローマ字をコピー', copy_readings:'読みをコピー',
  copy_done:'コピーしました',
  seg_add_q:'ここに分かち書きを追加しますか？', seg_del_q:'この分かち書きを削除しますか？',
  seg_hint2:'縦線をドラッグで移動、右クリックで削除、文字間をクリックで追加。',
  footer:'字音は<a href="https://siqyin.github.io/wugniu_zyinzozin/" target="_blank" rel="noopener">吳語字音查詢</a>、韻図位置は<a href="https://siqyin.github.io/wugniu_yundu/" target="_blank" rel="noopener">蘇滬混合腔韻圖</a>より。本ページでは推導しません。'
}};
function t(k){ return (I18N[lang]&&I18N[lang][k])||I18N.wu[k]||k; }

function applyLang(){
  document.documentElement.lang = lang==='en'?'en':(lang==='ja'?'ja':'zh-Hant');
  var ids={h1:'i-h1',sub:'i-sub',phon_btn:'i-phon-text',m_han:'m-han',m_py:'m-py',
    go:'btnGo',clear:'btnClear',copy:'btnCopy',hint:'i-hint',out_title:'i-out-title',
    rules_title:'i-rules-title',stats_title:'i-stats-title',seg_hint:'segHint'};
  for(var k in ids){ var el=document.getElementById(ids[k]); if(el) el.textContent=t(k); }
  document.getElementById('i-footer').innerHTML=t('footer');
  /* 與字音站、韻圖站雙向語言聯動：外鏈帶上當前語言 */
  document.querySelectorAll('#i-footer a[href*="wugniu_zyinzozin"],#i-footer a[href*="wugniu_yundu"]')
    .forEach(function(a){
      var base=a.getAttribute('href').split('?')[0];
      a.setAttribute('href', base + '?lang=' + encodeURIComponent(lang));
    });
  document.getElementById('src').placeholder=t('hint');
  /* 語言按鈕標籤與選中態（與字音站一致） */
  var lbl=document.getElementById('langBtnLabel');
  if(lbl) lbl.textContent = lang==='en'?'English':(lang==='ja'?'日本語':'漢語');
  document.querySelectorAll('.lang-menu-item').forEach(function(b){
    b.classList.toggle('active', b.dataset.lang===lang);
  });
  if(LOADED) setSync('ok',t('sync_ok'));
  syncHuheUI();
  syncDialectUI();
  renderRules();
  if(typeof refreshBubbles==='function') requestAnimationFrame(function(){ refreshBubbles(window.__bubblesReady===true); });
  if(document.getElementById('out').dataset.done==='1') doConvert();
}
/* ============================ 語言切換（照搬字音站/韻圖站機制） ============================
   優先級：?lang= 強制 > localStorage 手選 > 瀏覽器語言 > IP 歸屬地 > 英文兜底
   本機 / file: / 爬蟲不自動判斷。
   跨站聯動：字音站、韻圖站跳轉過來時都帶 ?lang=<code>，本站直接採用。
   ------------------------------------------------------------------------------- */
var LANG_KEY = 'wugniu-tsoewoe-lang';
var LANG_REGIONS = { wu: ['CN','HK','MO','TW'], ja: ['JP'] };
var LANG_SET = { wu:1, en:1, ja:1 };
var GEO = 'https://api.country.is/';
var GEO_ALT = 'https://www.cloudflare.com/cdn-cgi/trace';

function toLang(code){
  var c=String(code||'').toUpperCase();
  for(var k in LANG_REGIONS){ if(LANG_REGIONS[k].indexOf(c)>=0) return k; }
  return 'en';
}

function toggleLang(){
  var m=document.getElementById('langMenu');
  var b=document.getElementById('langBtn');
  var open=!m.classList.contains('open');
  m.classList.toggle('open', open);
  if(b) b.classList.toggle('open', open);
}
function closeLangMenu(){
  document.getElementById('langMenu').classList.remove('open');
  var b=document.getElementById('langBtn'); if(b) b.classList.remove('open');
}
function pickLang(l){
  if(!LANG_SET[l]) return;
  lang=l;
  try{ localStorage.setItem(LANG_KEY,l); }catch(e){}
  closeLangMenu();
  applyLang();
}

/* 依優先級自動判斷語言（只在沒有手選時生效） */
function autoDetectLang(){
  /* ① ?lang= 強制（含跨站聯動） */
  var forced=null;
  try{
    var q=/[?&]lang=([a-z]+)/i.exec(location.search);
    if(q){
      forced=q[1].toLowerCase();
      if(forced==='auto'){ try{ localStorage.removeItem(LANG_KEY); }catch(e){} forced=null; }
    }
  }catch(e){}
  if(forced && LANG_SET[forced]){ lang=forced; return true; }

  /* ② localStorage 手選：使用者的明確選擇永遠優先，本機預覽也照用 */
  try{
    var saved=localStorage.getItem(LANG_KEY);
    if(saved && LANG_SET[saved]){ lang=saved; return true; }
  }catch(e){}

  /* ③ 本機預覽不自動判斷（但要放在手選之後） */
  var H=location.hostname;
  var online = location.protocol!=='file:' && H && H!=='localhost' && H!=='127.0.0.1' && H!=='::1';
  /* ④ 爬蟲維持預設（吳語），免得搜尋引擎收錄到英文版 */
  var isBot=/bot|crawler|spider|slurp|yandex|baiduspider|googlebot|bingbot/i.test(navigator.userAgent||'');
  if(!online || isBot) return false;

  /* ⑤ 瀏覽器語言（中文／日文零請求即可判定） */
  var ls=(navigator.languages && navigator.languages.length)?navigator.languages:[navigator.language||''];
  for(var i=0;i<ls.length;i++){
    var l=String(ls[i]||'').toLowerCase();
    if(/^zh(-|$)/.test(l)){ lang='wu'; return true; }
    if(/^ja(-|$)/.test(l)){ lang='ja'; return true; }
  }

  /* ⑥ IP 歸屬地（非阻塞，先按預設顯示，拿到結果再切） */
  geoDetect();
  return false;
}

function geoDetect(){
  var apply=function(c){
    if(lang!=='wu' && lang!=='en') return;   /* 使用者已手選就不覆蓋 */
    var l=toLang(c);
    if(l!==lang){ lang=l; applyLang(); }
  };
  var alt=function(){
    try{
      var y=new XMLHttpRequest();
      y.open('GET',GEO_ALT,true); y.timeout=1500;
      y.onload=function(){
        var mm=/(?:^|\n)loc=([A-Za-z]{2})/.exec(y.responseText||'');
        apply(mm?mm[1]:'en');
      };
      y.send();
    }catch(e){}
  };
  try{
    var x=new XMLHttpRequest();
    x.open('GET',GEO,true); x.timeout=1500;
    x.onload=function(){
      try{ apply(JSON.parse(x.responseText).country); }catch(e){ alt(); }
    };
    x.onerror=x.ontimeout=alt;
    x.send();
  }catch(e){ alt(); }
}
document.addEventListener('click',function(e){
  if(!e.target.closest('.lang-switcher')) closeLangMenu();
  if(!e.target.closest('.huhe')) document.getElementById('huheMenu').classList.remove('on'); });

/* ============================ 模式 ============================ */
function setMode(m){
  mode=m;
  document.querySelectorAll('[data-mode]').forEach(function(b){
    b.classList.toggle('on',b.dataset.mode===m); });
  updateSegVisibility();
  if(typeof refreshBubbles==='function') requestAnimationFrame(function(){ refreshBubbles(window.__bubblesReady===true); });
  if(document.getElementById('out').dataset.done==='1') doConvert();
}
function setOut(o,format){
  outMode=o;
  if(format) readingFormat=format;
  syncOutButtons();
  updateSegVisibility();
  if(typeof refreshBubbles==='function') requestAnimationFrame(function(){ refreshBubbles(window.__bubblesReady===true); });
  if(document.getElementById('out').dataset.done==='1') doConvert();
}
function needSeg(){ return outMode==='rom'; }
function updateSegVisibility(){
  var on=needSeg();
  document.getElementById('segview').classList.toggle('on',on);
  document.getElementById('src').style.display=on?'none':'block';
  document.getElementById('segHint').style.display=on?'block':'none';
  if(on){ lastText=document.getElementById('src').value; renderSegEditor(); }
  renderRules();
}

/* ============================ 載入 ============================ */
function setSync(kind,text){
  document.getElementById('syncbar').className='syncbar'+(kind==='ok'?' ok':(kind==='warn'?' warn':''));
  document.getElementById('syncText').textContent=text;
}
function getJSON(u,fallback){
  return fetch(u,{cache:'no-cache'}).then(function(r){
    if(!r.ok) throw new Error(u); return r.json();
  }).catch(function(){ if(fallback!==undefined) return fallback; throw new Error(u); });
}
function loadWupin(){
  return fetch('data/ipa_wupin.csv',{cache:'no-cache'}).then(function(r){
    if(!r.ok) throw new Error('ipa_wupin.csv');
    return r.text();
  }).then(parseWupin).catch(function(err){
    console.warn(err);
    return null;  // 對照表缺失時仍可使用原有 IPA 和蘇滬混合腔
  });
}
function loadAll(){
  setSync('',t('sync_loading'));
  Promise.all([
    getJSON('data/dict.json'),
    getJSON('data/defaults.json',{}),
    getJSON('data/words.json',{}),
    getJSON('data/lexicon.json',{words:{},maxLen:1}),
    getJSON('data/meta.json',null),
    getJSON('data/rules.json',{}),
    getJSON('data/huhe.json',{}),
    getJSON('data/variants.json',{}),
    loadWupin()
  ]).then(function(r){
    DICT=r[0]; DEFAULTS=r[1]; WORDS=r[2]; LEX=r[3]; META=r[4]; RULES=r[5];
    HUHE=r[6]; VARIANTS=r[7]; WUPIN=r[8];
    LOADED=true; setSync('ok',t('sync_ok')); renderStats();
    checkUpstream();
    /* 還原上次選擇的方言（預設蘇滬混合腔） */
    try{
      var dl=localStorage.getItem('tsoewoe/dialect');
      if(dl && DL_META[dl] && dl!=='suhu'){ pickDialect(dl); }
      else { syncDialectUI(); }
    }catch(e){ syncDialectUI(); }
  }).catch(function(e){ console.error(e); setSync('warn',t('sync_fail')); });
}

/* ============================ 與字音站聯動 ============================
   本頁的字音是字音站 DB_suhu.json 的預處理快照（data/*.json）。
   這裡在背景比對「字音站線上那條 DB_suhu.json」的大小與 Last-Modified，
   若與我們快照時記錄的不同，就在狀態條提示「有新版字音，請更新」。
   真正的重建由 tools/update_from_upstream.py 完成（見 README）。
   ------------------------------------------------------------------- */
function checkUpstream(){
  if(!META||!META.db_url) return;
  var ctrl = (typeof AbortController!=='undefined') ? new AbortController() : null;
  var timer = setTimeout(function(){ if(ctrl) ctrl.abort(); }, 8000);
  var sep = META.db_url.indexOf('?')>=0 ? '&' : '?';
  fetch(META.db_url + sep + 't=' + Date.now(), {cache:'no-store'})
    .then(function(r){
      clearTimeout(timer);
      if(!r.ok) throw new Error('upstream '+r.status);
      var len = r.headers.get('Content-Length');
      var lm  = r.headers.get('Last-Modified');
      var sig = (len||'') + '|' + (lm||'');
      var known = META.upstream_sig || '';
      if(known && sig && sig !== known){
        setSync('warn', t('sync_stale'));
      }else if(sig){
        setSync('ok', t('sync_ok'));
      }
    })
    .catch(function(){ clearTimeout(timer); /* 連不上就維持本地快照，不報錯 */ });
}

/* ============================ 河湖韻按鈕 ============================ */
function toggleHuhe(){
  document.getElementById('huheMenu').classList.toggle('on');
}
function pickHuhe(m){
  huheMode=m;
  try{ localStorage.setItem('tsoewoe/huhe',m); }catch(e){}
  document.getElementById('huheMenu').classList.remove('on');
  syncHuheUI();
  if(document.getElementById('out').dataset.done==='1') doConvert();
}
function syncHuheUI(){
  var names={default:'huhe_default',hu:'huhe_hu',he:'huhe_he'};
  var shortNames={default:'默認',hu:'湖',he:'河'};
  document.getElementById('i-huhe').textContent=t('huhe');
  document.getElementById('h-default').textContent=t('huhe_default');
  document.getElementById('h-hu').textContent=t('huhe_hu');
  document.getElementById('h-he').textContent=t('huhe_he');
  document.querySelectorAll('[data-huhe]').forEach(function(b){
    b.classList.toggle('on', b.dataset.huhe===huheMode);
  });
  var cur = huheMode==='default' ? '' : (huheMode==='hu'?'〔湖〕':'〔河〕');
  document.getElementById('huheCur').textContent=cur;
  document.getElementById('h-btn').classList.toggle('on', huheMode!=='default');
}

/* ============================ 方言切換 ============================
   五種方言各自獨立：蘇滬混合腔用本站既有資料（dict/defaults/words/…），
   其餘四種原樣取自字音站，按需載入 data/dialect_<code>.json。
   切換時清空所有使用者選擇，避免方言之間串音。
   ------------------------------------------------------------------- */
var DL_META = {
  suhu:     {key:'dl_suhu',     file:null},
  qingmo:   {key:'dl_qingmo',   file:'data/dialect_qingmo.json'},
  suzhou:   {key:'dl_suzhou',   file:'data/dialect_suzhou.json'},
  shanghai: {key:'dl_shanghai', file:'data/dialect_shanghai.json'},
  pingtan:  {key:'dl_pingtan',  file:'data/dialect_pingtan.json'}
};

function isSuhu(){ return DIALECT==='suhu'; }

function pickDialect(code){
  if(!DL_META[code] || code===DIALECT) return;
  if(isSuhu() !== (code==='suhu')) outMode=code==='suhu'?'tone':'chars';
  DIALECT=code;
  try{ localStorage.setItem('tsoewoe/dialect', code); }catch(e){}
  /* 清空使用者選擇，避免跨方言串音 */
  picks={}; seps=null; sepsDeleted=null; lastText='';
  document.querySelectorAll('[data-dl]').forEach(function(b){
    b.classList.toggle('on', b.dataset.dl===code);
  });
  syncDialectUI();
  updateSegVisibility();
  if(typeof refreshBubbles==='function') requestAnimationFrame(function(){ refreshBubbles(window.__bubblesReady===true); });
  loadDialect(code).then(function(){
    if(DIALECT!==code) return;
    if(document.getElementById('out').dataset.done==='1') doConvert();
  });
}

function loadDialect(code){
  if(code==='suhu' || DL_CACHE[code]){ DLDATA = (code==='suhu')?null:DL_CACHE[code]; return Promise.resolve(); }
  var meta=DL_META[code];
  if(!meta||!meta.file) return Promise.resolve();
  DLDATA=null;
  setSync('', t('sync_loading'));
  return getJSON(meta.file, null).then(function(d){
    if(d) DL_CACHE[code]=d;
    if(DIALECT!==code) return;
    DLDATA=d;
    setSync(d?'ok':'warn', t(d?'sync_ok':'sync_fail'));
  });
}

/* 切換方言時更新按鈕文字與可用性 */
function syncDialectUI(){
  var lbl=document.getElementById('i-dialect');
  if(lbl) lbl.textContent=t('dialect');
  ['suhu','qingmo','suzhou','shanghai','pingtan'].forEach(function(c){
    var b=document.getElementById('d-'+c);
    if(b) b.textContent=t(DL_META[c].key);
  });
  document.getElementById('h-btn').style.display=isSuhu()?'':'none';
  document.querySelector('.modes').classList.toggle('reference',!isSuhu());
  document.querySelector('[data-seg="format"]').hidden=isSuhu();
  document.querySelectorAll('[data-out],[data-format]').forEach(function(b){
    b.textContent=t('o_'+(b.dataset.out||b.dataset.format));
    if(b.dataset.out) b.hidden=isSuhu()===(b.dataset.out==='chars');
  });
  syncOutButtons();
}

function syncOutButtons(){
  document.querySelectorAll('[data-out],[data-format]').forEach(function(b){
    var active=b.dataset.out ? b.dataset.out===outMode : b.dataset.format===readingFormat;
    b.classList.toggle('on',active);
    b.setAttribute('aria-pressed',String(active));
  });
}

/* ============================ 學堂式拼音 ============================ */
/* 表和字典可分別使用合字、分寫或組合附加符號。只規範查表鍵，原 IPA 照錄。 */
function ipaKey(s){
  return s.normalize('NFC').replace(/ɡ/g,'g').replace(/ʨ/g,'tɕ').replace(/ʥ/g,'dʑ')
    .replace(/ʦ/g,'ts').replace(/ʣ/g,'dz').replace(/ʧ/g,'tʃ').replace(/ʤ/g,'dʒ');
}

function parseWupin(csv){
  /* 兩欄純文字，第一行是欄名，空行之前為聲母、之後為韻母。
     m / n / ŋ 同時出現在兩段，不能把聲母當作任意可拼接的韻母。 */
  var initials=new Map(), finals=new Map(), part=initials;
  csv.trim().split(/\r?\n/).slice(1).forEach(function(line){
    if(!line.trim() || line.trim()===','){ part=finals; return; }
    var cells=line.split(',');
    if(cells.length!==2 || !cells[0].trim() || !cells[1].trim()) throw new Error('ipa_wupin.csv: '+line);
    part.set(ipaKey(cells[0].trim()),cells[1].trim());
  });
  if(!initials.size || !finals.size) throw new Error('ipa_wupin.csv: missing section');
  return {
    initials:Array.from(initials).sort(function(a,b){return b[0].length-a[0].length;}),
    finals:finals
  };
}

function spellSyllable(key){
  if(WUPIN.finals.has(key)) return WUPIN.finals.get(key);
  for(var pair of WUPIN.initials){
    if(!key.startsWith(pair[0])) continue;
    var rest=key.slice(pair[0].length);
    if(WUPIN.finals.has(rest)) return pair[1]+WUPIN.finals.get(rest);
  }
  return null;
}

function toWupin(ipa){
  if(!WUPIN) return '—';
  /* 蘇州話有「男:… 女:…」，上海話有共用末尾調號的並列音值（如 ioŋ/yŋ5）。 */
  return ipa.replace(/[^男女:：\s]+/g,function(group){
    var sharedTone=group.match(/\d*$/)[0];
    return group.split('/').map(function(syl){
      var tone=syl.match(/\d*$/)[0];
      var key=ipaKey(syl.slice(0,syl.length-tone.length));
      var spelling=spellSyllable(key);
      if(!spelling){
        /* 先用表中完整音值，查無對應時再去除成音節等附加標記。 */
        var base=key.replace(/[\u0329\u030dᵝᶽˠ]/g,'');
        if(base!==key) spelling=spellSyllable(base);
      }
      return spelling ? spelling+(tone||sharedTone) : '—';
    }).join('/');
  });
}

/* ============================ 讀音 ============================ */
/* 某字的候選組 —— 仿切韻推導器 convertArticle 的「異體字展開」思路：
   把該字與它對應的繁體字一起查，每個「不同的字 + 不同讀音」就是一個候選。
   繁體為標準形，所以繁體排在前面；一簡多繁時前端標紅，讓使用者自己挑。
   ------------------------------------------------------------------- */
function candidates(ch, wordHint){
  if(!isSuhu()){
    if(!DLDATA || !DLDATA.chars) return [];
    /* 簡體輸入與蘇滬混合腔同一套折繁：查 VARIANTS.s2t 候選組（繁體在前），
       只列該方言字表裡真的有收的繁體形；字表裡沒有任何對應繁體、
       但簡體鍵本身有收（上游字表以簡體為鍵的字）時，退回本字。
       「个不轉繁」這類例外**只屬蘇滬混合腔**（吳語裡个≠個）；
       其餘四種方言照原始簡繁關係折繁 —— VARIANTS.s2t 對這類字存的是
       恆等映射，改用 dict.json 的原始 s2t（个→個/箇）。 */
    var grp=(VARIANTS && VARIANTS.s2t && VARIANTS.s2t[ch]) || null;
    if(grp && RULES && RULES.noConvert && RULES.noConvert.indexOf(ch)>=0 &&
       DICT && DICT.s2t && DICT.s2t[ch]){
      var rawD=DICT.s2t[ch];
      if(!Array.isArray(rawD)) rawD=[rawD];
      if(!(rawD.length===1 && rawD[0]===ch)) grp=rawD;
    }
    if(grp && grp.length){
      var outD=[], seenD={};
      grp.forEach(function(trad){
        var r2=DLDATA.chars[trad];
        if(r2 && r2.length && !seenD[trad]){
          seenD[trad]=1;
          outD.push({ch:trad, readings:r2, converted:trad!==ch, from:ch});
        }
      });
      if(outD.length) return outD;
    }
    var rr=DLDATA.chars[ch];
    if(!rr || !rr.length) return [];
    return [{ch:ch, readings:rr}];
  }
  if(!DICT) return [];

  /* ① 詞級例外：如「个人」「个体」裡的「个」→「個」 */
  var cw=(RULES&&RULES.convertWords)||{};
  var w=wordHint||'';
  var trWord=cw[w];
  if(!trWord){
    for(var k in cw){ if(cw[k]===w){ trWord=w; break; } }
  }
  if(trWord && w.length===trWord.length){
    var pos=w.indexOf(ch);
    if(pos>=0){
      var trCh=trWord.charAt(pos);
      if(trCh && trCh!==ch && DICT.chars[trCh]){
        return [{ch:trCh, readings:DICT.chars[trCh], converted:true, from:ch}];
      }
    }
  }

  /* ② 不轉繁的字（如「个」）：固定用本字 */
  var noConv=(RULES&&RULES.noConvert)||[];
  var isNoConv = noConv.indexOf(ch)>=0;

  /* ③ 候選組：VARIANTS.s2t[ch] 已按「繁體在前、本字在後」排好 */
  var list = (VARIANTS && VARIANTS.s2t && VARIANTS.s2t[ch]) || null;
  if(isNoConv) list = DICT.chars[ch] ? [ch] : list;

  var out=[], seen={};
  if(list){
    list.forEach(function(trad){
      if(DICT.chars[trad] && !seen[trad]){
        seen[trad]=1;
        out.push({ch:trad, readings:DICT.chars[trad],
                  converted: trad!==ch, from: ch});
      }
    });
  }
  /* ④ 保底：候選組沒收錄時，本字若在字典裡就直接用 */
  if(!out.length && DICT.chars[ch]){
    out.push({ch:ch, readings:DICT.chars[ch], converted:false, from:ch});
  }
  return out;
}

/* 該字目前選定的讀音。wordHint = 該字所屬的詞（單字成詞就是它自己） */
function resolve(ch,idx,wordHint){
  /* 非蘇滬混合腔：原樣取字音站的音標，不做任何音系處理。
     簡體輸入照樣先折繁（candidates 內處理），一簡多繁同樣標藍讓使用者挑。 */
  if(!isSuhu()){
    var dl=DLDATA;
    if(!dl || !dl.chars){ return {ok:false,ch:ch,dialect:DIALECT}; }
    var dCands=candidates(ch, wordHint);
    if(!dCands.length) return {ok:false,ch:ch,dialect:DIALECT};
    var dp=picks[idx]||{};
    var dCi=(dp.ci!==undefined && dp.ci<dCands.length)?dp.ci:0;
    var rs=dCands[dCi].readings;
    if(!rs || !rs.length) return {ok:false,ch:ch,dialect:DIALECT};
    var dRi=(dp.ri!==undefined && dp.ri<rs.length)?dp.ri:0;
    var dRd=rs[dRi];
    var dTotal=0;
    for(var dc=0;dc<dCands.length;dc++){ dTotal+=dCands[dc].readings.length; }
    return {ok:true, ch:dCands[dCi].ch, ci:dCi, ri:dRi, readings:rs, cands:dCands,
            syl:dRd[0], origSyl:dRd[0], ipa:dRd[0], note:dRd[1]||'',
            multi:(dTotal>1), dialect:DIALECT};
  }
  var cands=candidates(ch, wordHint);
  if(!cands.length) return {ok:false,ch:ch};
  var p=picks[idx]||{};
  var ci=(p.ci!==undefined && p.ci<cands.length)?p.ci:0;
  var rs=cands[ci].readings;
  if(!rs || !rs.length) return {ok:false,ch:ch};
  var ri=(p.ri!==undefined && p.ri<rs.length)?p.ri:0;

  if(p.ri===undefined){
    var want=null;
    var isSingle = wordHint && wordHint.length===1;
    /* ① 單字成詞特例（如「在|我|該搭」的在 → leq8） */
    if(isSingle && RULES && RULES.singleOverride && RULES.singleOverride[ch]){
      want=RULES.singleOverride[ch];
    }
    /* ② 詞組既定讀音（繁體形為標準） */
    if(!want && wordHint && WORDS && WORDS[wordHint] && WORDS[wordHint].length && !isSingle){
      var w=WORDS[wordHint][0];
      for(var k=0;k<wordHint.length;k++){
        if(wordHint[k]===ch && w[k]){ want=w[k]; break; }
      }
    }
    /* ③ 逐字預設音（簡體字用它繁體對應的預設） */
    if(!want){
      want=DEFAULTS[cands[ci].ch];
      if(!want && VARIANTS && VARIANTS.s2t){
        var grp=VARIANTS.s2t[ch]||[];
        for(var g=0;g<grp.length && !want;g++){ want=DEFAULTS[grp[g]]; }
      }
    }
    if(want){ for(var i=0;i<rs.length;i++){ if(rs[i][0]===want){ ri=i; break; } } }
  }
  var rd=rs[ri];
  /* 河湖韻規範化：優先級高於逐字默認音 —— 原型先按規則選出，再規範化 */
  var shown=normHuhe(rd[0]);
  var shownIpa=ipaOf(shown, rd[0]);
  /* 標紅的唯一判據：**存在不止一個可能的讀音**。
     · 多音字：同一個字有多條讀音 → 標紅
     · 一簡多繁：一個簡體對應多個繁體，各繁體又有各自的讀音 → 等於有多個可能的音 → 標紅
     · 一簡一繁且該繁體只有一個讀音 → 只有唯一讀音 → **不標紅**
     所以不能拿「本字被折成繁體」當判據（槍→槍、來→來 這種只有唯一音，誤標了）。 */
  var totalPossible = 0;
  for(var ci2=0; ci2<cands.length; ci2++){ totalPossible += cands[ci2].readings.length; }
  return {ok:true,ch:cands[ci].ch,ci:ci,ri:ri,readings:rs,cands:cands,
          syl:shown, origSyl:rd[0], ipa:shownIpa,
          note:rd[2]||'',
          multi:(totalPossible > 1)};
}

/* ============================ 河湖韻規範化 ============================
   湖韻 u[uᵝ] 與河韻 ou[əuᵝ] 是同一個音位的兩個音值變體。
   逐字默認音／詞內特例等規則寫的是「原型」（dict.json 原樣），
   套完規則之後，才依 huheMode 把音節規範化成湖形或河形。
   —— 因此本規範化的優先級高於逐字默認音。
   ------------------------------------------------------------------- */
var HUHE_VAR_INIS = ['t','th','n','l','k','kh','g','h','ng','ts','tsh','s','z'];

function isHuheSyl(syl){
  if(!syl) return false;
  var m=/^([a-z]+)([0-9])$/.exec(syl);
  if(!m) return false;
  var letters=m[1];
  var ini='';
  for(var i=0;i<INITIALS.length;i++){ if(letters.indexOf(INITIALS[i])===0){ ini=INITIALS[i]; break; } }
  var tail=letters.slice(ini.length);
  if(ini==='gh' && tail==='ou') return true;      /* 匣母河形，湖形為 wu */
  if(ini==='' && (tail==='u'||tail==='ou')) return true;
  if(ini==='' && tail==='wu') return true;
  if(HUHE_VAR_INIS.indexOf(ini)>=0 && (tail==='u'||tail==='ou')) return true;
  return false;
}

/* 把音節規範化成指定取向：'hu' 全走湖、'he' 全走河、其餘依默認規則 */
function normHuhe(syl){
  if(!HUHE || !isHuheSyl(syl)) return syl;
  var m=/^([a-z]+)([0-9])$/.exec(syl);
  if(!m) return syl;
  var letters=m[1], tone=m[2];
  var ini='';
  for(var i=0;i<INITIALS.length;i++){ if(letters.indexOf(INITIALS[i])===0){ ini=INITIALS[i]; break; } }
  var tail=letters.slice(ini.length);

  var wantHu;
  if(huheMode==='hu') wantHu=true;
  else if(huheMode==='he') wantHu=false;
  else {
    /* 默認：零聲母（u/wu）走湖；其餘有變體的聲母走河；匣母本就是河形 */
    if(ini==='') wantHu=true;
    else wantHu=(HUHE.defaultHe||[]).indexOf(ini)<0;
  }
  var target;
  if(wantHu){
    target = HUHE.toHu[syl];
    if(target) return target;
    /* 已是湖形就直接用 */
    if((ini===''&&tail==='u')||(ini===''&&tail==='wu')||
       (ini!=='gh'&&HUHE_VAR_INIS.indexOf(ini)>=0&&tail==='u')) return syl;
    return syl;
  } else {
    target = HUHE.toHe[syl];
    if(target) return target;
    if((ini===''&&tail==='ou')||(ini==='gh'&&tail==='ou')||
       (HUHE_VAR_INIS.indexOf(ini)>=0&&tail==='ou')) return syl;
    return syl;
  }
}

/* 給彈窗用：這個音節在目前取向下的顯示形 */
function displaySyl(syl){ return normHuhe(syl); }

/* 音標：依規範化後的音節查表；查不到就用原音節的音標 */
function ipaOf(syl, origSyl){
  if(!HUHE||!HUHE.ipa) return '';
  if(HUHE.ipa[syl]) return HUHE.ipa[syl];
  if(origSyl && HUHE.ipa[origSyl]) return HUHE.ipa[origSyl];
  return '';
}

/* ============================ 正字法 ============================ */
var INITIALS=['gn','ng','tsh','chi','shi','ji','ts','ph','th','kh','ci','gh',
              'p','b','m','f','v','t','d','n','l','k','g','h','s','z'];
var APOS={m:1,n:1,l:1,gn:1};
function splitSyl(s){
  var m=/^([a-z]+)([0-9])?$/.exec(s||'');
  if(!m) return null;
  var letters=m[1], tone=m[2]?+m[2]:null, ini='';
  for(var i=0;i<INITIALS.length;i++){ if(letters.indexOf(INITIALS[i])===0){ ini=INITIALS[i]; break; } }
  return {letters:letters,tone:tone,initial:ini,final:letters.slice(ini.length)};
}
/* 一個詞（音節陣列）→ 拼音文 */
function orthographize(syls){
  if(!syls.length) return '';
  var p=syls.map(splitSyl).filter(Boolean);
  if(!p.length) return '';
  var f=p[0], head;
  if(f.tone===1){ head="'"+f.letters; }
  else if(APOS[f.initial]&&(f.tone===3||f.tone===5||f.tone===7)){
    head = f.final ? (f.initial+"'"+f.final) : ("'"+f.letters);
  } else { head=f.letters; }
  var rest='';
  for(var i=1;i<p.length;i++) rest+=p[i].letters;
  return head+rest;
}
/* 句首字母大寫（無論前面有沒有小撇） */
function capitalizeFirst(s){
  for(var i=0;i<s.length;i++){
    if(/[a-z]/.test(s[i])) return s.slice(0,i)+s[i].toUpperCase()+s.slice(i+1);
  }
  return s;
}

/* ============================ 分詞 ============================ */
function isHan(c){ return /^[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]$/.test(c); }
function allHan(a){ for(var i=0;i<a.length;i++){ if(!isHan(a[i])) return false; } return true; }

/* 正向最大匹配：先取最長的吳語詞；同長度取權重高的 */
function autoSegment(chars){
  /* 非蘇滬混合腔：沒有對應詞表，逐字切分（標點仍附著前一字） */
  if(!isSuhu()){
    var o2=[];
    for(var k=0;k<chars.length;k++){
      if(!isHan(chars[k])){
        if(o2.length) o2[o2.length-1].push(chars[k]); else o2.push([chars[k]]);
      }else o2.push([chars[k]]);
    }
    return o2;
  }
  var out=[], i=0, n=chars.length, maxL=LEX?LEX.maxLen:1;
  while(i<n){
    if(!isHan(chars[i])){
      /* 標點／空白：附著在前一個詞上（「儂。」不拆成「儂|。」） */
      if(out.length) out[out.length-1].push(chars[i]);
      else out.push([chars[i]]);
      i++; continue;
    }
    var bestLen=1, bestW=0;
    var lim=Math.min(maxL,n-i);
    for(var L=lim;L>=2;L--){
      var sub=chars.slice(i,i+L);
      if(!allHan(sub)) continue;
      var w=chars.slice(i,i+L).join('');
      var wt=LEX&&LEX.words[w];
      if(wt&&(L>bestLen||(L===bestLen&&wt>bestW))){ bestLen=L; bestW=wt; }
    }
    out.push(chars.slice(i,i+bestLen));
    i+=bestLen;
  }
  return out;
}

/* 把句子切成「詞的陣列」。
   自動切分點來自詞表；使用者新增／刪除的切分點以 seps / sepsDeleted 覆蓋。
   注意：這裡的 pos 是「全文累計位置」，與 renderSegEditor 的計法必須一致。 */
var _segGpos = 0;   /* 由 splitSentencesForSeg 逐句累計 */

function segmentSentence(sent, startPos){
  var chars=Array.from(sent);
  var base=autoSegment(chars);
  var pos = (startPos===undefined) ? 0 : startPos;
  var hasManual = (seps && seps.size) || (sepsDeleted && sepsDeleted.size);
  var out=[], cur=[];
  for(var w=0;w<base.length;w++){
    var word=base[w];
    for(var i=0;i<word.length;i++){
      var isAutoBreak = (i===0 && w>0);
      var manualAdd = seps && seps.has(pos);
      var manualDel = sepsDeleted && sepsDeleted.has(pos);
      var doBreak;
      if(manualDel) doBreak=false;
      else if(manualAdd) doBreak=true;
      else doBreak=isAutoBreak;
      if(pos>0 && doBreak && cur.length){ out.push(cur); cur=[]; }
      cur.push(word[i]);
      pos++;
    }
  }
  if(cur.length) out.push(cur);
  return out;
}

/* 逐句套用、正確累計全文位置 */
function segmentAll(text){
  var res=[], pos=0;
  splitSentences(text).forEach(function(sent){
    res.push({sent:sent, words:segmentSentence(sent, pos), start:pos});
    pos += Array.from(sent).length;
  });
  return res;
}

/* ============================ 句子切分 ============================ */
var SENT_END='。！？!?…\n';
function splitSentences(text){
  var out=[], buf='';
  var chars=Array.from(text);
  for(var i=0;i<chars.length;i++){
    buf+=chars[i];
    if(SENT_END.indexOf(chars[i])>=0){ out.push(buf); buf=''; }
  }
  if(buf.trim()) out.push(buf);
  return out.filter(function(s){ return s.trim().length>0; });
}

/* ============================ 分詞編輯器 ============================
   自動切分點來自分詞詞表；使用者可以：
     · 拖動已有小豎槓到別處（移動）
     · 右鍵小豎槓 → 刪除
     · 點字與字之間的間隙 → 確認後新增
   實際切分 = 自動切分點 ∪ seps − sepsDeleted
   ------------------------------------------------------------------- */
function autoBoundaries(text){
  /* 回傳自動切分的邊界位置集合（全文累計字元位置） */
  var b=new Set(), gpos=0;
  splitSentences(text).forEach(function(sent){
    var words=segmentSentence(sent);
    words.forEach(function(word,wi){
      if(wi>0) b.add(gpos);
      gpos+=word.length;
    });
  });
  return b;
}

function effectiveBoundaries(text){
  var b=autoBoundaries(text);
  if(seps) seps.forEach(function(x){ b.add(x); });
  if(sepsDeleted) sepsDeleted.forEach(function(x){ b.delete(x); });
  /* 0 與 text.length 是句首句尾，不算切分點 */
  b.delete(0); b.delete(text.length);
  return b;
}

function renderSegEditor(){
  var text=lastText||'';
  var view=document.getElementById('segview');
  if(!text.trim()){ view.innerHTML=''; return; }
  if(seps===null) seps=new Set();
  if(sepsDeleted===null) sepsDeleted=new Set();

  var cuts=effectiveBoundaries(text);
  var chars=Array.from(text);
  var html='';
  for(var i=0;i<chars.length;i++){
    var c=chars[i];
    if(i>0){
      if(cuts.has(i)){
        html+='<span class="sepmark" data-pos="'+i+'" title="拖動可移動；右鍵刪除">|</span>';
      }else{
        html+='<span class="gap" data-pos="'+i+'" title="點擊在此加分詞"></span>';
      }
    }
    html+='<span class="seg" data-i="'+i+'">'+esc(c)+'</span>';
  }
  view.innerHTML=html;
}

/* ---- 找出滑鼠位置對應的「最接近字間隙」位置 ---- */
function nearestGap(view, clientX){
  var segs=view.querySelectorAll('.seg');
  if(!segs.length) return null;
  var best=null, bestDist=1e9;
  for(var i=0;i<segs.length;i++){
    var r=segs[i].getBoundingClientRect();
    /* 每個字的左右邊界都可能是間隙（位置 i 或 i+1） */
    var cands=[[i, Math.abs(clientX-r.left)],[i+1, Math.abs(clientX-r.right)]];
    for(var k=0;k<cands.length;k++){
      if(cands[k][1]<bestDist){ bestDist=cands[k][1]; best=cands[k][0]; }
    }
  }
  return best;
}

/* ---- 移動：拖動小豎槓 ---- */
var dragFrom=null, dragEl=null;
document.addEventListener('mousedown', function(e){
  var m = e.target.closest ? e.target.closest('#segview .sepmark') : null;
  if(!m) return;
  if(e.button!==0) return;          /* 只有左鍵拖動 */
  e.preventDefault();
  dragFrom = parseInt(m.getAttribute('data-pos'),10);
  dragEl = m;
  m.classList.add('dragging');
});

document.addEventListener('mouseover', function(e){
  if(dragFrom===null) return;
  var m = e.target.closest ? e.target.closest('#segview .sepmark') : null;
  if(m && m!==dragEl) m.classList.add('dropzone');
});
document.addEventListener('mouseout', function(e){
  var m = e.target.closest ? e.target.closest('#segview .sepmark') : null;
  if(m) m.classList.remove('dropzone');
});

document.addEventListener('mouseup', function(e){
  if(dragFrom===null){ return; }
  var view=document.getElementById('segview');
  var from=dragFrom;
  if(dragEl) dragEl.classList.remove('dragging');
  var to=null;

  /* 若放開在另一個小豎槓上 → 合併到那個位置（等於刪掉自己） */
  var over = e.target.closest ? e.target.closest('#segview .sepmark') : null;
  if(over && over!==dragEl){
    to = parseInt(over.getAttribute('data-pos'),10);
  }else if(view.contains(e.target) || e.target===view){
    to = nearestGap(view, e.clientX);
  }
  dragFrom=null;
  if(dragEl) dragEl.classList.remove('dropzone');
  dragEl=null;

  if(to===null || to===from) { renderSegEditor(); return; }
  moveCut(text_of(), from, to);
});

function text_of(){ return lastText||''; }

function moveCut(text, from, to){
  if(seps===null) seps=new Set();
  if(sepsDeleted===null) sepsDeleted=new Set();
  var n=text.length;
  if(to<=0 || to>=n) return;
  var auto=autoBoundaries(text);
  /* 起點：從原位置移除（若原本是自動切分，記入 deleted；否則從 seps 移除） */
  if(auto.has(from)) sepsDeleted.add(from);
  seps.delete(from);
  /* 終點：新增（若終點本來是自動切分，取消其 deleted） */
  if(auto.has(to)) sepsDeleted.delete(to);
  else seps.add(to);
  renderSegEditor();
  if(document.getElementById('out').dataset.done==='1') doConvert();
}

/* ---- 刪除：右鍵小豎槓 ---- */
document.addEventListener('contextmenu', function(e){
  var m = e.target.closest ? e.target.closest('#segview .sepmark') : null;
  if(!m) return;
  e.preventDefault();
  var pos=parseInt(m.getAttribute('data-pos'),10);
  if(isNaN(pos)) return;
  showConfirm(t('seg_del_q'), function(){
    if(seps===null) seps=new Set();
    if(sepsDeleted===null) sepsDeleted=new Set();
    var auto=autoBoundaries(text_of());
    if(auto.has(pos)) sepsDeleted.add(pos);
    seps.delete(pos);
    renderSegEditor();
    if(document.getElementById('out').dataset.done==='1') doConvert();
  });
});

/* ---- 新增：點字間隙 ---- */
document.addEventListener('click', function(e){
  var g = e.target.closest ? e.target.closest('#segview .gap') : null;
  if(!g) return;
  e.preventDefault();
  e.stopPropagation();
  var pos=parseInt(g.getAttribute('data-pos'),10);
  if(isNaN(pos)) return;
  showConfirm(t('seg_add_q'), function(){
    if(seps===null) seps=new Set();
    if(sepsDeleted===null) sepsDeleted=new Set();
    var auto=autoBoundaries(text_of());
    if(auto.has(pos)) sepsDeleted.delete(pos);
    seps.add(pos);
    renderSegEditor();
    if(document.getElementById('out').dataset.done==='1') doConvert();
  });
});

/* ---- 極簡確認彈窗（不用原生 confirm，維持視覺一致） ---- */
function showConfirm(msg, onYes){
  closeConfirm();
  var box=document.createElement('div');
  box.id='cfm';
  box.innerHTML='<div class="cfm-in"><p>'+esc(msg)+'</p>'
    + '<div class="cfm-btns"><button class="cfm-no">'+esc(t('cancel'))+'</button>'
    + '<button class="cfm-yes">'+esc(t('confirm'))+'</button></div></div>';
  document.body.appendChild(box);
  box.querySelector('.cfm-yes').onclick=function(ev){ ev.stopPropagation(); closeConfirm(); onYes(); };
  box.querySelector('.cfm-no').onclick=function(ev){ ev.stopPropagation(); closeConfirm(); };
  box.onclick=function(ev){ if(ev.target===box) closeConfirm(); };
}
function closeConfirm(){
  var b=document.getElementById('cfm');
  if(b) b.remove();
}

/* ============================ 轉換 ============================ */
/* 同一個字的 IPA 和吳拼共用一個可點擊的單元，換行時也不拆開。 */
function renderDialectReading(token,r){
  function addLine(cls,text){
    var line=document.createElement('span');
    line.className=cls;
    line.textContent=text;
    token.appendChild(line);
  }
  var ipa=r.ok?r.ipa:'xxxx0';
  if(readingFormat!=='wupin') addLine('ipa',ipa);
  if(readingFormat!=='ipa'){
    var spelling=r.ok?toWupin(ipa):'xxxx0';
    var missing=spelling.includes('—');
    addLine(missing?'wupin unmapped':'wupin',spelling);
    if(missing) token.title=ipa;
  }
}

function doConvert(){
  if(!LOADED){ setSync('warn',t('sync_fail')); return; }
  var text=needSeg()?lastText:document.getElementById('src').value;
  if(!text||!text.trim()){ alertBox(t('empty')); return; }
  lastText=text;

  var sentences=splitSentences(text);
  var outEl=document.getElementById('out');
  outEl.innerHTML='';
  outEl.dataset.done='1';
  /* #out 的 CSS 是 display:none，必須加上 .on 才會顯示 —— 否則內容生成了卻是空白 */
  outEl.classList.add('on');
  document.getElementById('outSec').style.display='block';

  var gIdx=0, unknowns=[], varCount=0;

  /* 先算出每句的（起始位置, 詞陣列），確保分詞點的全域位置正確 */
  var segPlan = segmentAll(text);
  var sentIndex = 0;

  sentences.forEach(function(sent,si){
    var words = segPlan[si] ? segPlan[si].words : segmentSentence(sent, segPlan[si] ? segPlan[si].start : 0);

    /* 先把這一句的每個字解析好：word 是它所屬的詞（給詞組既定讀音用） */
    var plan=[];   /* [{ch, idx, isHan, res, wordStart}] */
    words.forEach(function(word){
      for(var i=0;i<word.length;i++){
        var ch=word[i];
        var idx=gIdx;
        var isH=isHan(ch);
        plan.push({ch:ch, idx:idx, isHan:isH,
                   res: isH?resolve(ch,idx,word.join('')):null,
                   wordStart:i===0});
        gIdx++;
      }
    });

    var div=document.createElement('div');
    div.className='sent';
    var no=document.createElement('span');
    no.className='no'; no.textContent=(si+1);
    div.appendChild(no);

    /* ---- 漢字行 ---- */
    if(mode==='han'){
      var hanline=document.createElement('div');
      hanline.className='hanline';
      plan.forEach(function(it){
        if(!it.isHan){
          var sp=document.createElement('span');
          sp.className='punct-tok'; sp.textContent=it.ch;
          hanline.appendChild(sp); return;
        }
        var r=it.res;
        var span=document.createElement('span');
        span.className='tok';
        if(!r.ok){ span.classList.add('unk'); span.textContent=it.ch; unknowns.push(it.ch); }
        else{
          span.textContent=r.ch;
          if(r.multi){ span.classList.add('var'); varCount++; }
          if(picks[it.idx]) span.classList.add('picked');
          (function(ii,ss){ span.onclick=function(ev){ ev.stopPropagation(); openPop(ii,ss); }; })(it.idx,span);
        }
        hanline.appendChild(span);
      });
      div.appendChild(hanline);
    }

    /* ---- 拼音行 ---- */
    var pyline=document.createElement('div');
    pyline.className='pyline'+(mode==='py'?' plain':'');

    if(outMode==='rom'){
      /* 拼音文：詞內連寫、詞間空格、句首大寫
         缺字（該方言未收）→ 單獨成詞，寫作 xxxx，前後各留一個空格，標紅 */
      var out='', pos=0;
      words.forEach(function(word){
        var syls=[], ok=true, allPunct=true;
        for(var i=0;i<word.length;i++){
          var it=plan[pos+i];
          if(!it) continue;
          if(it.isHan){ allPunct=false; }
          if(!it.isHan) continue;
          if(!it.res.ok){ ok=false; continue; }
          syls.push(it.res.syl);
        }
        var piece;
        if(!ok){
          /* 整個詞裡有缺字：該詞改用「逐字 xxxx 串」，每個缺字單獨成詞 */
          piece='\\u0000MISS\\u0000';
        }else{
          piece=(syls.length)?orthographize(syls):word.join('');
        }
        if(!out||allPunct) out+=piece;
        else out+=' '+piece;
        pos+=word.length;
      });
      pyline.textContent=capitalizeFirst(out);
      /* 把佔位符換成標紅的 xxxx（DOM 方式，才能上色） */
      if(pyline.textContent.indexOf('MISS')>=0){
        pyline.textContent='';
        var txt=capitalizeFirst(out);
        txt.split('\\u0000').forEach(function(seg){
          if(seg==='MISS'){
            var m=document.createElement('span');
            m.className='tok miss';
            m.textContent='xxxx';
            pyline.appendChild(m);
          }else if(seg!==''){
            pyline.appendChild(document.createTextNode(seg));
          }
        });
      }
    } else {
      /* 帶調拼音、IPA 和學堂式拼音共用逐字選音。 */
      if(!isSuhu()) pyline.classList.add('dialect',readingFormat==='both'?'paired':readingFormat+'-only');
      var pos2=0;
      words.forEach(function(word){
        var wspan=document.createElement('span');
        wspan.className='tokword';
        for(var i=0;i<word.length;i++){
          var it=plan[pos2+i];
          if(!it){ continue; }
          if(!it.isHan){
            var p=document.createElement('span');
            p.className='punct-tok'; p.textContent=it.ch;
            wspan.appendChild(p); continue;
          }
          var r=it.res;
          var s=document.createElement('span');
          s.className='tok';
          if(isSuhu()) s.textContent=r.ok?r.syl:'xxxx0';
          else renderDialectReading(s,r);
          if(!r.ok){
            s.classList.add('miss');
          }
          else{
            if(r.multi){ s.classList.add('var'); varCount++; }
            if(picks[it.idx]) s.classList.add('picked');
            (function(ii,ss){ s.onclick=function(ev){ ev.stopPropagation(); openPop(ii,ss); }; })(it.idx,s);
          }
          wspan.appendChild(s);
        }
        pyline.appendChild(wspan);
        pos2+=word.length;
      });
    }
    div.appendChild(pyline);
    outEl.appendChild(div);
  });

  /* 提示 */
  var tips=[];
  if(unknowns.length){
    var uniq=[]; unknowns.forEach(function(c){ if(uniq.indexOf(c)<0) uniq.push(c); });
    tips.push('<b>'+esc(uniq.join('、'))+'</b> '+esc(t('no_read')));
  }
  if(varCount) tips.push(esc(t('var_hint'))+' '+esc(t('note_choosing')));
  if(outEl.querySelector('.unmapped')) tips.push(esc(t(WUPIN?'missing_wupin':'wupin_error')));
  if(tips.length){
    var nb=document.createElement('div');
    nb.className='notebar warn';
    nb.innerHTML=tips.join('<br>');
    outEl.appendChild(nb);
  }

  /* 每句右側的複製鈕 */
  Array.prototype.forEach.call(outEl.querySelectorAll('.sent'), function(div){
    var btn=document.createElement('button');
    btn.className='sentcopy';
    btn.textContent=t('copy_line');
    btn.onclick=function(ev){ ev.stopPropagation(); copySentence(div, btn); };
    div.appendChild(btn);
  });

  /* 底部複製列：左「複製全文」，右「複製全部拼音」 */
  var bar=document.createElement('div');
  bar.className='outbar';
  bar.innerHTML='<div class="ob-left"><button class="primary" id="copyAll">'
    + esc(t('copy_all')) + '</button></div>'
    + '<div class="ob-right"><button id="copyPy">' + esc(t(isSuhu()?'copy_py':'copy_readings')) + '</button></div>';
  outEl.appendChild(bar);
  bar.querySelector('#copyAll').onclick=function(){ copyFull(this); };
  bar.querySelector('#copyPy').onclick=function(){ copyPinyinOnly(this); };
}

/* ============================ 複製 ============================
   每句按漢字、IPA、拼音的顯示順序分行，避免逐字交錯複製。
   資料直接從已渲染的 DOM 取，確保反映使用者當場選定的字音。
   ------------------------------------------------------------------- */
function readingText(py){
  if(!py.classList.contains('dialect')) return py.innerText.replace(/\u00a0/g,' ').trim();
  var rows=py.classList.contains('paired')?['ipa','wupin']:
    [py.classList.contains('ipa-only')?'ipa':'wupin'];
  return rows.map(function(cls){
    return Array.from(py.querySelectorAll('.tokword'),function(word){
      return Array.from(word.querySelectorAll('.'+cls+',.punct-tok'),function(tok){
        return tok.textContent;
      }).join('');
    }).join(' ').trim();
  }).join('\n');
}

function sentenceText(div){
  var han=div.querySelector('.hanline');
  var py=div.querySelector('.pyline');
  var lines=[];
  if(han) lines.push(han.innerText.replace(/\u00a0/g,' ').trim());
  if(py) lines.push(readingText(py));
  /* 「僅拼音」模式沒有漢字行，就只有拼音 */
  return lines.filter(function(x){ return x.length>0; }).join('\n');
}

function copySentence(div, btn){
  var txt=sentenceText(div);
  doCopyText(txt, function(){ flashBtn(btn, t('copy_done')); });
}

function copyFull(btn){
  var out=document.getElementById('out');
  var parts=[];
  Array.prototype.forEach.call(out.querySelectorAll('.sent'), function(div){
    var t1=sentenceText(div);
    if(t1) parts.push(t1);
  });
  /* 句子之間空一行，符合「一行字一行拼音」的閱讀節奏 */
  doCopyText(parts.join('\n\n'), function(){ flashBtn(btn, t('copy_done')); });
}

function copyPinyinOnly(btn){
  var out=document.getElementById('out');
  var lines=[];
  Array.prototype.forEach.call(out.querySelectorAll('.sent'), function(div){
    var py=div.querySelector('.pyline');
    if(py){
      var txt=readingText(py);
      if(txt) lines.push(txt);
    }
  });
  doCopyText(lines.join('\n'), function(){ flashBtn(btn, t('copy_done')); });
}

function flashBtn(btn, label){
  if(!btn) return;
  var old=btn.textContent;
  btn.classList.add('done');
  btn.textContent=label;
  setTimeout(function(){ btn.classList.remove('done'); btn.textContent=old; }, 1400);
}

function doCopyText(txt, onOk){
  if(!txt){ alertBox(t('nocopy')); return; }
  if(navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(txt).then(onOk).catch(function(){ legacyCopy(txt, onOk); });
  }else{
    legacyCopy(txt, onOk);
  }
}

/* 舊瀏覽器／非安全上下文的回退 */
function legacyCopy(txt, onOk){
  try{
    var ta=document.createElement('textarea');
    ta.value=txt;
    ta.style.position='fixed'; ta.style.left='-9999px'; ta.style.top='0';
    document.body.appendChild(ta);
    ta.select();
    var ok=document.execCommand('copy');
    document.body.removeChild(ta);
    if(ok && onOk) onOk(); else alertBox(t('nocopy'));
  }catch(e){ alertBox(t('nocopy')); }
}

/* 依全域索引取字 */
function charAtFlatIndex(idx){
  var sentences=splitSentences(lastText);
  var g=0;
  for(var s=0;s<sentences.length;s++){
    var words=segmentSentence(sentences[s]);
    for(var w=0;w<words.length;w++){
      for(var c=0;c<words[w].length;c++){
        if(g===idx) return words[w][c];
        g++;
      }
    }
  }
  return null;
}

/* 依全域索引取該字所屬的詞 */
function wordAtFlatIndex(idx){
  var sentences=splitSentences(lastText);
  var g=0;
  for(var s=0;s<sentences.length;s++){
    var words=segmentSentence(sentences[s]);
    for(var w=0;w<words.length;w++){
      var n=words[w].length;
      if(idx>=g && idx<g+n) return words[w].join('');
      g+=n;
    }
  }
  return null;
}

/* ============================ 彈出：選字音 ============================ */
var popIdx=null, popWord=null;
function openPop(idx,anchor){
  if(!LOADED) return;
  var ch=charAtFlatIndex(idx);
  if(!ch) return;
  popIdx=idx;
  popWord=wordAtFlatIndex(idx);
  var cands=candidates(ch, popWord||null);
  document.getElementById('popCh').textContent=ch;
  var body=document.getElementById('popBody');
  body.innerHTML='';

  if(!cands.length){
    document.getElementById('popAlt').textContent='';
    body.innerHTML='<div class="noread">'+esc(t('no_read'))+'</div>';
  } else {
    /* 繁體候選：簡體輸入時列出它對應的全部繁體，讓使用者挑 */
    var tradList=cands.map(function(c){return c.ch;});
    document.getElementById('popAlt').textContent =
      (cands.length>1 || cands[0].ch!==ch)
        ? (t('alt_label')+tradList.join(' / ')) : '';
    var p=picks[idx]||{};
    var curCi=(p.ci!==undefined&&p.ci<cands.length)?p.ci:0;
    var curRi=p.ri;
    if(curRi===undefined && !isSuhu()) curRi=0;
    if(curRi===undefined){
      /* 預設選中：先看逐字預設音，简体字用它繁体对应的預設 */
      var def=DEFAULTS[cands[curCi].ch];
      if(!def && VARIANTS && VARIANTS.s2t){
        var grp=VARIANTS.s2t[ch]||[];
        for(var g=0;g<grp.length && !def;g++){ def=DEFAULTS[grp[g]]; }
      }
      curRi=0;
      if(def){ for(var i=0;i<cands[curCi].readings.length;i++){ if(cands[curCi].readings[i][0]===def){ curRi=i; break; } } }
    }
    cands.forEach(function(cand,ci){
      cand.readings.forEach(function(rd,ri){
        /* 蘇滬混合腔的讀音是 [音節,音標,註記] 三元組；其餘四種方言是
           [音標,註記] 兩元組（音標本身含調），欄位含義不同，分開渲染。 */
        var isDl=!isSuhu();
        var syl=isDl?(readingFormat==='ipa'?null:toWupin(rd[0])):rd[0];
        var ipa=isDl?rd[0]:rd[1];
        var note=isDl?(rd[1]||''):(rd[2]||'');
        var pos=(!isDl && DICT.pos && DICT.pos[syl])||'';
        var row=document.createElement('div');
        row.className='row';
        if(ci===curCi&&ri===curRi) row.classList.add('sel');
        var h='';
        if(syl) h+='<span class="syl">'+esc(syl)+'</span>';
        h+='<span class="ipa">['+esc(ipa)+']</span>';
        if(pos) h+='<span class="pos">'+esc(pos)+'</span>';
        if(!isDl && !/[0-9]$/.test(syl)) h+='<span class="note">'+esc(t('note_untone'))+'</span>';
        /* 顯示這一條屬於哪個繁體形（簡體輸入時尤其必要） */
        if(cands.length>1 || cand.ch!==ch)
          h+='<span class="chtag">'+esc(cand.ch)+'</span>';
        if(note) h+='<span class="note">'+esc(note)+'</span>';
        row.innerHTML=h;
        row.onclick=function(ev){
          ev.stopPropagation();
          picks[idx]={ci:ci,ri:ri};
          closePop(); doConvert();
        };
        body.appendChild(row);
      });
    });
  }
  var pop=document.getElementById('pop');
  pop.classList.add('on');
  positionPop(anchor);
}
function positionPop(anchor){
  var pop=document.getElementById('pop');
  var r=anchor.getBoundingClientRect();
  var pr=pop.getBoundingClientRect();
  var left=Math.min(r.left,window.innerWidth-pr.width-10);
  if(left<8) left=8;
  var top=r.bottom+6;
  if(top+pr.height>window.innerHeight-8) top=Math.max(8,r.top-pr.height-6);
  pop.style.left=left+'px'; pop.style.top=top+'px';
}
function closePop(){ document.getElementById('pop').classList.remove('on'); popIdx=null; }
document.addEventListener('click',function(e){ if(!e.target.closest('#pop')) closePop(); });
window.addEventListener('resize',closePop);

/* ============================ 雜項 ============================ */
function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
  .replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function alertBox(msg){
  var nb=document.createElement('div');
  nb.className='notebar warn tmp'; nb.textContent=msg;
  var card=document.querySelector('.card');
  card.appendChild(nb);
  setTimeout(function(){ nb.remove(); },2600);
}
function doClear(){
  document.getElementById('src').value='';
  lastText=''; picks={}; seps=null;
  document.getElementById('segview').innerHTML='';
  var outEl=document.getElementById('out');
  outEl.innerHTML='';
  outEl.dataset.done='';
  outEl.classList.remove('on');   /* 清空時要一併移除 .on，否則下次轉換前的空狀態仍是 display:block */
  document.getElementById('outSec').style.display='none';
}
document.getElementById('src').addEventListener('input',function(){
  var v=this.value;
  if(v!==lastText){ seps=null; picks={}; }
  lastText=v;
  if(needSeg()) renderSegEditor();
});

/* ============================ 規則表 ============================ */
function renderRules(){
  var zh=(lang!=='en'&&lang!=='ja');
  var head= zh?['規則','說明','例子']:(lang==='ja'?['規則','説明','例']:['Rule','Description','Example']);
  var rows= zh?[
    ['詞內連寫','以詞為單位連寫音節，詞與詞之間以空格分隔','<code>白相 beq8sian1</code> → <code>beqsian</code>；<code>去白相 chi5 beq8sian1</code> → <code>chi beqsian</code>'],
    ['詞首陰平（調 1）','在詞首音節前加小撇','<code>雞排 ci1ba2</code> → <code>\'ciba</code>'],
    ['詞首 m/n/l/gn ＋ 調 3・5・7','在聲母後、韻母前加小撇','<code>美好 me3hau3</code> → <code>m\'ehau</code>'],
    ['詞首 m/n/l/gn ＋ 調 1','只在音節前加一只小撇','<code>蠻好 me1hau3</code> → <code>\'mehau</code>'],
    ['詞首 er1','在音節前加小撇','<code>兒戲 er1shi5</code> → <code>\'ershi</code>'],
    ['其餘調類（2・3・5・6・7・8）','一律不標','<code>作興 tsoq7shin1</code> → <code>tsoqshin</code>'],
    ['小撇字元','一律 U+0027 APOSTROPHE，不用 U+2019','<code>\'</code> = U+0027'],
    ['句首大寫','句首的第一個字母要大寫，無論它前面有沒有小撇','<code>\'ershi</code> → <code>\'Ershi</code>'],
    ['多音字','以藍色標示；預設取一個音，點擊可從全部字音中挑選','<code>儂 non6</code>（另有 non2 / ne6）']
  ]:[
    ['Join within a word','Syllables of one word are written together; words are separated by spaces','<code>白相 beq8sian1</code> → <code>beqsian</code>'],
    ['Word-initial tone 1','Apostrophe before the syllable','<code>雞排 ci1ba2</code> → <code>\'ciba</code>'],
    ['Word-initial m/n/l/gn + 3/5/7','Apostrophe between initial and final','<code>美好 me3hau3</code> → <code>m\'ehau</code>'],
    ['Word-initial m/n/l/gn + 1','Only an apostrophe before the syllable','<code>蠻好 me1hau3</code> → <code>\'mehau</code>'],
    ['Word-initial er1','Apostrophe before the syllable','<code>兒戲 er1shi5</code> → <code>\'ershi</code>'],
    ['All other tones (2/3/5/6/7/8)','No mark','<code>作興 tsoq7shin1</code> → <code>tsoqshin</code>'],
    ['Apostrophe','Always U+0027 APOSTROPHE, never U+2019','<code>\'</code> = U+0027'],
    ['Sentence case','The first letter of a sentence is capitalised, apostrophe or not','<code>\'ershi</code> → <code>\'Ershi</code>'],
    ['Polyphonic characters','All shown in blue; a default is chosen, click to pick any reading','<code>儂 non6</code> (also non2 / ne6)']
  ];
  /* 日文規則表（原本誤用英文，現補齊） */
  if(lang==='ja') rows=[
    ['語内連写','語を単位として音節を連写し、語と語の間は空格で区切る','<code>白相 beq8sian1</code> → <code>beqsian</code>；<code>去白相 chi5 beq8sian1</code> → <code>chi beqsian</code>'],
    ['語頭の陰平（調 1）','語頭音節の前にアポストロフィを付ける','<code>雞排 ci1ba2</code> → <code>\'ciba</code>'],
    ['語頭 m/n/l/gn ＋ 調 3・5・7','声母の後・韻母の前にアポストロフィを付ける','<code>美好 me3hau3</code> → <code>m\'ehau</code>'],
    ['語頭 m/n/l/gn ＋ 調 1','音節の前にアポストロフィを一つだけ付ける','<code>蠻好 me1hau3</code> → <code>\'mehau</code>'],
    ['語頭 er1','音節の前にアポストロフィを付ける','<code>兒戲 er1shi5</code> → <code>\'ershi</code>'],
    ['その他の調類（2・3・5・6・7・8）','一切付けない','<code>作興 tsoq7shin1</code> → <code>tsoqshin</code>'],
    ['アポストロフィ','常に U+0027 APOSTROPHE、U+2019 は使わない','<code>\'</code> = U+0027'],
    ['文頭の大文字','文の最初の文字は大文字にする（アポストロフィの有無を問わない）','<code>\'ershi</code> → <code>\'Ershi</code>'],
    ['多音字','青色で表示；既定の読みを一つ示し、クリックで他の読みを選べる','<code>儂 non6</code>（他に non2 / ne6）']
  ];
  var html='<table class="rules"><thead><tr>'+head.map(function(h){
    return '<th>'+h+'</th>'; }).join('')+'</tr></thead><tbody>';
  rows.forEach(function(r){
    html+='<tr><td>'+esc(r[0])+'</td><td>'+esc(r[1])+'</td><td>'+r[2]+'</td></tr>';
  });
  html+='</tbody></table>';
  document.getElementById('rulesBody').innerHTML=html;
}

/* ============================ 統計 ============================ */
function renderStats(){
  if(!META||!META.stats) return;
  var s=META.stats;
  var items=[['單字',s.single_chars],['讀音',s.readings],
    ['小韻音節',s.distinct_tone_syllables],['韻圖位置',s.positions],
    ['多音字',s.multi_reading_chars],['簡繁對',s.s2t_pairs],['吳語詞',s.lexicon_words]];
  var html='';
  items.forEach(function(it){
    if(it[1]===undefined||it[1]===null) return;
    html+='<div class="stat"><b>'+it[1]+'</b>'+esc(it[0])+'</div>';
  });
  document.getElementById('statsBody').innerHTML=html;
  document.getElementById('statsSec').style.display='block';
}

/* ============================ 啟動 ============================ */
(function init(){
  /* 語言：先跑自動判斷（?lang= 強制／跨站聯動／localStorage／瀏覽器／IP） */
  try{ autoDetectLang(); }catch(e){}
  try{ var h=localStorage.getItem('tsoewoe/huhe'); if(h) huheMode=h; }catch(e){}
  applyLang(); syncHuheUI(); updateSegVisibility(); loadAll();
  initBubbles();
})();

/* ============================ 蘇滬混合腔音系說明（與韻圖、字音站同一份表格） ============================ */
var PHON_HTML = __PHON_HTML_JSON__;
function openPhon(){
  var body=document.getElementById('phonBody');
  if(!body) return;
  body.innerHTML = PHON_HTML[lang] || PHON_HTML.wu || '';
  var ov=document.getElementById('phonOverlay'); if(ov) ov.classList.add('open');
  document.body.style.overflow='hidden';
}
function closePhon(){
  var ov=document.getElementById('phonOverlay'); if(!ov) return;
  ov.classList.remove('open'); document.body.style.overflow='';
}
document.addEventListener('keydown', function(e){ if(e.key==='Escape') closePhon(); });

/* ============================ Material You 動效：氣泡指示器與漣漪 ============================ */
function moveLangBubble(animate){
  var menu=document.getElementById('langMenu'), bubble=document.getElementById('langBubble');
  if(!menu||!bubble) return;
  var active=menu.querySelector('.lang-menu-item.active,.lang-menu-item.cur');
  if(!active) return;
  if(animate===false) menu.classList.add('no-anim');
  var mr=menu.getBoundingClientRect(), ar=active.getBoundingClientRect();
  bubble.style.width=ar.width+'px';
  bubble.style.transform='translateX('+(ar.left-mr.left)+'px)';
  if(animate===false){ void bubble.offsetWidth; menu.classList.remove('no-anim'); }
}
function moveSegBubble(group, animate){
  var bubble=group.querySelector('.seg-bubble'); if(!bubble) return;
  var active=group.querySelector('.mode-btn.on');
  if(!active){ bubble.style.opacity='0'; return; }
  bubble.style.opacity='1';
  if(animate===false) group.classList.add('no-anim');
  var gr=group.getBoundingClientRect(), ar=active.getBoundingClientRect();
  bubble.style.width=ar.width+'px';
  bubble.style.transform='translateX('+(ar.left-gr.left)+'px)';
  if(animate===false){ void bubble.offsetWidth; group.classList.remove('no-anim'); }
}
function moveDialectBubble(animate){
  var host=document.getElementById('dialectRow'), bubble=document.getElementById('dlBubble');
  if(!host||!bubble) return;
  var active=host.querySelector('.dl-btn.on'); if(!active){ bubble.style.opacity='0'; return; }
  bubble.style.opacity='1';
  if(animate===false) bubble.classList.add('no-anim');
  var hr=host.getBoundingClientRect(), ar=active.getBoundingClientRect();
  bubble.style.width=ar.width+'px';
  bubble.style.height=ar.height+'px';
  bubble.style.transform='translate('+(ar.left-hr.left-host.clientLeft)+'px,'+(ar.top-hr.top-host.clientTop)+'px)';
  if(animate===false){ void bubble.offsetWidth; bubble.classList.remove('no-anim'); }
}
function refreshBubbles(animate){
  moveLangBubble(animate);
  document.querySelectorAll('.seg-group').forEach(function(g){ moveSegBubble(g, animate); });
  moveDialectBubble(animate);
}
function initBubbles(){
  refreshBubbles(false);
  window.__bubblesReady=true;
  if(document.fonts&&document.fonts.ready) document.fonts.ready.then(function(){ refreshBubbles(false); });
  window.addEventListener('resize', function(){ refreshBubbles(false); });
  window.addEventListener('load', function(){ refreshBubbles(false); });
  document.addEventListener('pointerdown', function(e){
    if(e.pointerType==='mouse' && e.button!==0) return;
    var host=e.target.closest ? e.target.closest('.go,.ghost,.outbar button,.lang-menu-item,.mode-btn,.dl-btn,.huhe-menu button,#cfm button,#pop .ph .close,.sentcopy') : null;
    if(!host) return;
    var rect=host.getBoundingClientRect(), size=Math.max(rect.width,rect.height)*2.1;
    var ink=document.createElement('span'); ink.className='ripple-ink';
    ink.style.width=size+'px'; ink.style.height=size+'px';
    ink.style.left=(e.clientX-rect.left-size/2)+'px'; ink.style.top=(e.clientY-rect.top-size/2)+'px';
    host.appendChild(ink);
    ink.addEventListener('animationend', function(){ ink.remove(); });
    window.setTimeout(function(){ if(ink.parentNode) ink.remove(); }, 800);
  }, {passive:true});
}

"""


HEAD = """<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>吳語拼音轉換器</title>
<meta name="description" content="吳語拼音轉換器：把漢字轉換成吳語五種方言的讀音（蘇滬混合腔帶調拼音與拼音文正字法）。字音即時取自吳語字音查詢站，不自行推導。">
<meta name="theme-color" content="#1a5276">
<link rel="icon" href="favicon.ico?v=2" sizes="16x16 32x32 48x48 64x64">
<link rel="apple-touch-icon" href="apple-touch-icon.png?v=2">
<style>
__FONTFACE__
__CSS__
</style>
</head>
<body>
"""

TAIL = """
<script>
__JS__
</script>
</body>
</html>
"""


def main():
    import json
    fontface_path = os.path.join(ROOT, "fonts", "fontface.css")
    fontface = ""
    if os.path.exists(fontface_path):
        with open(fontface_path, encoding="utf-8") as f:
            fontface = f.read()
    else:
        print("  (no fonts/fontface.css — 先跑 make_font.py)", file=sys.stderr)

    extra_face = ('@font-face{font-family:"LXGW WenKai";font-style:normal;font-weight:400;font-display:swap;'
        'src:local("LXGW WenKai"),local("霞鶩文楷"),url("fonts/wk-phon.woff2") format("woff2");'
        'unicode-range:U+00B2,U+00B3,U+00B9,U+00E0,U+00E1,U+00E2,U+00E3,U+00EC,U+00EE,U+00F8,U+00F9,U+00FB,'
        'U+0101,U+011B,U+014B,U+01CE,U+01DC,U+01F0,U+0251,U+0254,U+0255,U+0261,U+0264,U+0266,U+026A,'
        'U+026F,U+0272,U+027F,U+0291,U+0294,U+02AE,U+02B0,U+0303,U+031D,U+031E,U+0329,U+1D5D,U+1DBD,'
        'U+2013,U+2018,U+2019,U+201C,U+201D,U+2074}')
    if fontface:
        fontface = fontface + "\n" + extra_face
    else:
        fontface = extra_face
    phon_dict = {}
    for _l in ("wu", "en", "ja"):
        with open(os.path.join(ROOT, "data", "phon_%s.html" % _l), encoding="utf-8") as _f:
            phon_dict[_l] = _f.read()
    html = HEAD.replace("__FONTFACE__", fontface) \
               .replace("__CSS__", CSS) + BODY + TAIL.replace("__JS__", JS)
    html = html.replace("__PHON_HTML_JSON__", json.dumps(phon_dict, ensure_ascii=False))

    out = os.path.join(ROOT, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", out, len(html), "bytes")


if __name__ == "__main__":
    main()
