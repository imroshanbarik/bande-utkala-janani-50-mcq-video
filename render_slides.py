# -*- coding: utf-8 -*-
"""
Renders ultra-crisp 1280x720 Odia MCQ slide PNGs using Playwright + Chromium
with authentic Noto Sans Oriya HarfBuzz shaping.

Slides generated:
  - intro.png
  - q{id:02d}_ask.png    (Question + 4 options, neutral ready state)
  - q{id:02d}_t3.png     (Thinking countdown: 3)
  - q{id:02d}_t2.png     (Thinking countdown: 2)
  - q{id:02d}_t1.png     (Thinking countdown: 1)
  - q{id:02d}_ans.png    (Answer revealed in emerald + Teacher's Odia Explanation card)
  - outro.png
"""
import html
import os
import sys
import time
from playwright.sync_api import sync_playwright

sys.path.insert(0, "/home/antigravity/buj_video")
from mcqs_data import (
    MCQS,
    INTRO_TITLE,
    INTRO_SUBTITLE,
    INTRO_BADGE,
    TEACHER_NAME,
    to_odia_num,
)

SLIDES_DIR = "/home/antigravity/buj_video/slides"
os.makedirs(SLIDES_DIR, exist_ok=True)

SHARED_CSS = """
@import url('data:text/css,');
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1280px;
  height: 720px;
  overflow: hidden;
  background: #080E1D;
  color: #F1F5F9;
  font-family: "Noto Sans Oriya", "Noto Sans", sans-serif;
  -webkit-font-smoothing: antialiased;
}

.canvas {
  position: relative;
  width: 1280px;
  height: 720px;
  background-color: #080E1D;
  background-image:
    radial-gradient(ellipse 75% 48% at 50% -10%, rgba(99, 102, 241, 0.22), transparent 65%),
    radial-gradient(ellipse 55% 40% at 92% 8%, rgba(20, 184, 166, 0.16), transparent 60%),
    radial-gradient(ellipse 50% 45% at 8% 95%, rgba(245, 158, 11, 0.10), transparent 60%),
    linear-gradient(to right, rgba(148, 163, 184, 0.055) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(148, 163, 184, 0.055) 1px, transparent 1px);
  background-size: 100% 100%, 100% 100%, 100% 100%, 38px 38px, 38px 38px;
  display: flex;
  flex-direction: column;
}

/* Subtle decorative Odia-inspired top golden accent bar */
.top-stripe {
  height: 5px;
  width: 100%;
  background: linear-gradient(90deg, #F59E0B 0%, #14B8A6 50%, #6366F1 100%);
  flex-shrink: 0;
}

/* Header */
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 40px 12px 40px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  background: rgba(15, 23, 42, 0.65);
  flex-shrink: 0;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 14px;
}
.chapter-pill {
  background: linear-gradient(135deg, rgba(245, 158, 11, 0.22), rgba(245, 158, 11, 0.08));
  border: 1px solid rgba(251, 191, 36, 0.45);
  color: #FCD34D;
  font-size: 15px;
  font-weight: 700;
  padding: 6px 15px 8px 15px;
  line-height: 1.45;
  border-radius: 999px;
  letter-spacing: 0.2px;
}
.header-title {
  font-size: 23px;
  font-weight: 700;
  color: #F8FAFC;
  line-height: 1.35;
}
.header-sub {
  font-size: 13px;
  color: #94A3B8;
  font-weight: 400;
  line-height: 1.4;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 14px;
}
.teacher-pill {
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(30, 41, 59, 0.85);
  border: 1px solid rgba(56, 189, 248, 0.30);
  padding: 6px 16px 6px 8px;
  border-radius: 999px;
}
.teacher-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #06B6D4, #6366F1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
  font-weight: 700;
  color: white;
}
.teacher-info {
  display: flex;
  flex-direction: column;
  line-height: 1.28;
}
.teacher-role {
  font-size: 10.5px;
  color: #67E8F9;
  font-weight: 700;
  letter-spacing: 0.4px;
}
.teacher-name {
  font-size: 14.5px;
  color: #F1F5F9;
  font-weight: 700;
}
.counter-pill {
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.28), rgba(14, 165, 233, 0.22));
  border: 1px solid rgba(129, 140, 248, 0.5);
  color: #E0E7FF;
  font-size: 18px;
  font-weight: 700;
  padding: 8px 18px 9px 18px;
  line-height: 1.4;
  border-radius: 12px;
  min-width: 150px;
  text-align: center;
}

/* Progress track */
.progress-track {
  height: 5px;
  width: 100%;
  background: rgba(30, 41, 59, 0.9);
  flex-shrink: 0;
}
.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #06B6D4 0%, #10B981 60%, #FBBF24 100%);
  border-radius: 0 3px 3px 0;
}

/* Main question area */
.main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 22px 42px 16px 42px;
  gap: 18px;
  min-height: 0;
}

/* Question card */
.q-card {
  position: relative;
  background: linear-gradient(180deg, rgba(20, 30, 56, 0.95) 0%, rgba(14, 22, 42, 0.96) 100%);
  border: 1.5px solid rgba(99, 102, 241, 0.35);
  border-radius: 20px;
  padding: 20px 30px 24px 30px;
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.06);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.q-meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.q-badges {
  display: flex;
  align-items: center;
  gap: 10px;
}
.q-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: rgba(6, 182, 212, 0.16);
  border: 1px solid rgba(34, 211, 238, 0.45);
  color: #67E8F9;
  font-size: 16px;
  font-weight: 700;
  padding: 5px 15px 7px 15px;
  line-height: 1.45;
  border-radius: 999px;
}
.bonus-badge {
  background: rgba(245, 158, 11, 0.18);
  border: 1px solid rgba(251, 191, 36, 0.5);
  color: #FCD34D;
  font-size: 14.5px;
  font-weight: 700;
  padding: 5px 14px 7px 14px;
  line-height: 1.45;
  border-radius: 999px;
}
.status-chip {
  font-size: 15px;
  font-weight: 700;
  padding: 6px 16px 8px 16px;
  line-height: 1.48;
  border-radius: 999px;
}
.status-ask {
  background: rgba(99, 102, 241, 0.18);
  border: 1px solid rgba(129, 140, 248, 0.4);
  color: #C7D2FE;
}
.status-think {
  background: rgba(245, 158, 11, 0.22);
  border: 1px solid rgba(251, 191, 36, 0.6);
  color: #FDE68A;
}
.status-ans {
  background: rgba(16, 185, 129, 0.22);
  border: 1px solid rgba(52, 211, 153, 0.6);
  color: #6EE7B7;
}
.q-text {
  font-size: 31px;
  font-weight: 700;
  line-height: 1.56;
  color: #FFFFFF;
}
.q-text.compact {
  font-size: 27px;
  line-height: 1.52;
}

/* 2x2 Options Grid */
.options-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.opt {
  display: flex;
  align-items: center;
  gap: 16px;
  background: rgba(17, 26, 48, 0.92);
  border: 1.5px solid rgba(148, 163, 184, 0.24);
  border-radius: 16px;
  padding: 15px 20px;
  min-height: 76px;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
}
.opt-key {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: rgba(30, 41, 59, 0.95);
  border: 1.5px solid rgba(100, 116, 139, 0.55);
  color: #38BDF8;
  font-size: 24px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.opt-text {
  font-size: 24px;
  font-weight: 600;
  color: #E2E8F0;
  line-height: 1.38;
  flex: 1;
}
.opt.correct {
  background: linear-gradient(135deg, rgba(6, 78, 59, 0.95) 0%, rgba(4, 120, 87, 0.65) 100%);
  border: 2.5px solid #34D399;
  box-shadow: 0 0 28px rgba(16, 185, 129, 0.32), inset 0 1px 0 rgba(167, 243, 208, 0.25);
}
.opt.correct .opt-key {
  background: #10B981;
  border-color: #6EE7B7;
  color: #022C22;
}
.opt.correct .opt-text {
  color: #FFFFFF;
  font-weight: 700;
}
.opt-check {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #10B981;
  color: #022C22;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: 900;
  flex-shrink: 0;
}
.opt.dim {
  opacity: 0.42;
  border-color: rgba(148, 163, 184, 0.14);
}

/* Bottom panel: either Thinking Countdown OR Answer Explanation */
.bottom-zone {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 0;
}

.prompt-bar {
  width: 100%;
  background: rgba(15, 23, 42, 0.72);
  border: 1px dashed rgba(100, 116, 139, 0.45);
  border-radius: 16px;
  padding: 18px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #CBD5E1;
  font-size: 20px;
  font-weight: 600;
}
.prompt-wave {
  display: flex;
  align-items: center;
  gap: 5px;
}
.wave-bar {
  width: 5px;
  border-radius: 3px;
  background: #22D3EE;
}

/* Countdown Timer card */
.timer-card {
  width: 100%;
  background: linear-gradient(135deg, rgba(120, 53, 15, 0.42), rgba(15, 23, 42, 0.88));
  border: 2px solid rgba(251, 191, 36, 0.55);
  border-radius: 18px;
  padding: 14px 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 0 28px rgba(245, 158, 11, 0.18);
}
.timer-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.timer-heading {
  font-size: 24px;
  font-weight: 700;
  color: #FDE68A;
}
.timer-sub {
  font-size: 16px;
  color: #E2E8F0;
}
.timer-ring-wrap {
  display: flex;
  align-items: center;
  gap: 16px;
}
.timer-circle {
  position: relative;
  width: 82px;
  height: 82px;
}
.timer-circle svg {
  transform: rotate(-90deg);
}
.timer-num {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 36px;
  font-weight: 700;
  color: #FEF08A;
}

/* Explanation card */
.exp-card {
  width: 100%;
  background: linear-gradient(135deg, rgba(15, 23, 42, 0.96) 0%, rgba(17, 36, 48, 0.94) 100%);
  border: 1.5px solid rgba(45, 212, 191, 0.48);
  border-left: 7px solid #10B981;
  border-radius: 16px;
  padding: 18px 28px 20px 28px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.3);
}
.exp-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.exp-title {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 700;
  color: #5EEAD4;
  line-height: 1.45;
}
.ans-tag {
  background: rgba(16, 185, 129, 0.22);
  border: 1px solid rgba(52, 211, 153, 0.55);
  color: #A7F3D0;
  font-size: 16.5px;
  font-weight: 700;
  padding: 5px 16px 7px 16px;
  line-height: 1.45;
  border-radius: 999px;
}
.exp-body {
  font-size: 22px;
  line-height: 1.58;
  color: #F1F5F9;
  font-weight: 400;
}

/* Footer */
.footer {
  height: 42px;
  padding: 0 42px;
  border-top: 1px solid rgba(148, 163, 184, 0.14);
  background: rgba(5, 10, 22, 0.85);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13.5px;
  line-height: 1.45;
  color: #94A3B8;
  flex-shrink: 0;
}
.footer strong {
  color: #E2E8F0;
}

/* INTRO / OUTRO HERO */
.hero-canvas {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 80px;
  text-align: center;
  position: relative;
}
.hero-badge {
  display: inline-block;
  background: rgba(245, 158, 11, 0.18);
  border: 1.5px solid rgba(251, 191, 36, 0.55);
  color: #FDE68A;
  font-size: 20px;
  font-weight: 700;
  padding: 9px 26px 11px 26px;
  line-height: 1.45;
  border-radius: 999px;
  margin-bottom: 22px;
}
.hero-title {
  font-size: 74px;
  font-weight: 700;
  color: #FFFFFF;
  line-height: 1.28;
  text-shadow: 0 6px 32px rgba(99, 102, 241, 0.4);
  margin-bottom: 14px;
}
.hero-sub {
  font-size: 26px;
  color: #A5F3FC;
  font-weight: 600;
  margin-bottom: 34px;
}
.hero-cards {
  display: flex;
  gap: 22px;
  margin-bottom: 36px;
}
.hero-stat {
  background: rgba(15, 23, 42, 0.82);
  border: 1.5px solid rgba(148, 163, 184, 0.25);
  border-radius: 18px;
  padding: 18px 34px;
  min-width: 210px;
}
.hero-stat-num {
  font-size: 36px;
  font-weight: 700;
  color: #34D399;
  line-height: 1.25;
}
.hero-stat-label {
  font-size: 17px;
  color: #CBD5E1;
  margin-top: 6px;
}
.hero-teacher {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  background: rgba(30, 41, 59, 0.88);
  border: 1.5px solid rgba(56, 189, 248, 0.4);
  padding: 10px 28px 10px 12px;
  border-radius: 999px;
}
.hero-teacher-av {
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: linear-gradient(135deg, #06B6D4, #6366F1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: 700;
  color: #FFFFFF;
}
.hero-teacher-text {
  text-align: left;
  line-height: 1.28;
}
.hero-teacher-role {
  font-size: 13px;
  color: #67E8F9;
  font-weight: 700;
}
.hero-teacher-name {
  font-size: 20px;
  color: #FFFFFF;
  font-weight: 700;
}
.outro-tips {
  background: rgba(15, 23, 42, 0.86);
  border: 1.5px solid rgba(45, 212, 191, 0.42);
  border-radius: 20px;
  padding: 22px 42px;
  margin-bottom: 32px;
  text-align: left;
  max-width: 900px;
}
.outro-tip-line {
  font-size: 21px;
  color: #E2E8F0;
  line-height: 1.8;
}
"""


def build_intro_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="or">
<head><meta charset="UTF-8"><style>{SHARED_CSS}</style></head>
<body>
<div class="canvas">
  <div class="top-stripe"></div>
  <div class="hero-canvas">
    <div class="hero-badge">ଦଶମ ଶ୍ରେଣୀ • MIL ଓଡ଼ିଆ • ପ୍ରଥମ ପଦ୍ୟ</div>
    <h1 class="hero-title">{html.escape(INTRO_TITLE)}</h1>
    <div class="hero-sub">କାନ୍ତକବି ଲକ୍ଷ୍ମୀକାନ୍ତ ମହାପାତ୍ର • ଓଡ଼ିଶା ରାଜ୍ୟ ସଙ୍ଗୀତ</div>
    <div class="hero-cards">
      <div class="hero-stat">
        <div class="hero-stat-num">୫୦ଟି</div>
        <div class="hero-stat-label">MCQ ପ୍ରଶ୍ନ ଓ ଉତ୍ତର</div>
      </div>
      <div class="hero-stat">
        <div class="hero-stat-num" style="color:#FCD34D;">୩ ସେକେଣ୍ଡ</div>
        <div class="hero-stat-label">ଭାବିବା ପାଇଁ ସମୟ</div>
      </div>
      <div class="hero-stat">
        <div class="hero-stat-num" style="color:#67E8F9;">ସହଜ ବ୍ୟାଖ୍ୟା</div>
        <div class="hero-stat-label">ଶିକ୍ଷକଙ୍କ ସହ ଅଧ୍ୟୟନ</div>
      </div>
    </div>
    <div class="hero-teacher">
      <div class="hero-teacher-av">ଶି</div>
      <div class="hero-teacher-text">
        <div class="hero-teacher-role">ଶିକ୍ଷକ / ପ୍ରସ୍ତୁତକର୍ତ୍ତା</div>
        <div class="hero-teacher-name">{html.escape(TEACHER_NAME)}</div>
      </div>
    </div>
  </div>
  <div class="footer">
    <div><strong>ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ</strong> — ୫୦ଟି ବହୁ ବିକଳ୍ପ ପ୍ରଶ୍ନ (MCQ) ଓ ସଠିକ୍ ବ୍ୟାଖ୍ୟା</div>
    <div>BSE Odisha Class X Board Exam Preparation</div>
  </div>
</div>
</body></html>"""


def build_outro_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="or">
<head><meta charset="UTF-8"><style>{SHARED_CSS}</style></head>
<body>
<div class="canvas">
  <div class="top-stripe"></div>
  <div class="hero-canvas">
    <div class="hero-badge" style="border-color:#34D399;color:#A7F3D0;background:rgba(16,185,129,0.18);">✓ ସମ୍ପୂର୍ଣ୍ଣ ହେଲା — ୫୦ / ୫୦ ପ୍ରଶ୍ନ</div>
    <h1 class="hero-title" style="font-size:62px;">ବହୁତ ବଢ଼ିଆ ପିଲାମାନେ!</h1>
    <div class="hero-sub" style="margin-bottom:26px;">‘ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ’ — ୫୦ଟି MCQ ଆଲୋଚନା ସମାପ୍ତ</div>
    <div class="outro-tips">
      <div class="outro-tip-line">★ କବିତାର ପ୍ରତିଟି ପଂକ୍ତି ଓ ଶୂନ୍ୟସ୍ଥାନ ପୂରଣ ନିୟମିତ ଅଭ୍ୟାସ କରନ୍ତୁ।</div>
      <div class="outro-tip-line">★ କଠିନ ଶବ୍ଦାର୍ଥ: ପୟୋଧି (ସମୁଦ୍ର), ଶୀକର (ଜଳକଣା), ଶାଳି (ଧାନ), ଉଟଜ (କୁଟୀର), ତଟିନୀ (ନଦୀ)।</div>
      <div class="outro-tip-line">★ ଗୁରୁତ୍ୱପୂର୍ଣ୍ଣ ତଥ୍ୟ: ୧୯୧୨ ବାଲେଶ୍ଵର ଉତ୍କଳ ସମ୍ମିଳନୀ • ୭ ଜୁନ ୨୦୨୦ ରାଜ୍ୟ ସଙ୍ଗୀତ ମାନ୍ୟତା।</div>
    </div>
    <div class="hero-teacher">
      <div class="hero-teacher-av">ଶି</div>
      <div class="hero-teacher-text">
        <div class="hero-teacher-role">ଶୁଭକାମନା ସହ — ଶିକ୍ଷକ</div>
        <div class="hero-teacher-name">{html.escape(TEACHER_NAME)}</div>
      </div>
    </div>
  </div>
  <div class="footer">
    <div><strong>ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ!</strong> — ମନଦେଇ ପାଠ ପଢ଼ନ୍ତୁ, ନିଶ୍ଚୟ ସଫଳ ହେବେ।</div>
    <div>BSE Odisha Class X • MIL Odia</div>
  </div>
</div>
</body></html>"""


def build_question_html(q: dict, mode: str, countdown: int = 0) -> str:
    """
    mode: 'ask' | 'think' | 'ans'
    countdown: 3, 2, 1 when mode == 'think'
    """
    qid = q["id"]
    odia_id = to_odia_num(qid)
    odia_total = to_odia_num(50)
    pct = (qid / 50.0) * 100.0
    ans_key = q["answer"]
    q_len = len(q["question"])
    q_class = "q-text compact" if q_len > 62 else "q-text"

    bonus_html = '<span class="bonus-badge">ଅତିରିକ୍ତ ପ୍ରଶ୍ନ</span>' if q.get("bonus") else ""

    if mode == "ask":
        status_html = '<span class="status-chip status-ask">● ପ୍ରଶ୍ନ ଶୁଣନ୍ତୁ</span>'
    elif mode == "think":
        status_html = f'<span class="status-chip status-think">⏱ ଭାବିବାର ସମୟ ({to_odia_num(countdown)})</span>'
    else:
        status_html = '<span class="status-chip status-ans">✓ ସଠିକ୍ ଉତ୍ତର</span>'

    opts_html_parts = []
    for key in ["କ", "ଖ", "ଗ", "ଘ"]:
        val = html.escape(q["options"][key])
        if mode == "ans":
            if key == ans_key:
                cls = "opt correct"
                check = '<div class="opt-check">✓</div>'
            else:
                cls = "opt dim"
                check = ""
        else:
            cls = "opt"
            check = ""
        opts_html_parts.append(
            f'<div class="{cls}"><div class="opt-key">{key}</div>'
            f'<div class="opt-text">{val}</div>{check}</div>'
        )
    opts_html = "\n".join(opts_html_parts)

    if mode == "ask":
        bottom_html = """
        <div class="prompt-bar">
          <div>ପ୍ରଶ୍ନଟିକୁ ମନଦେଇ ଶୁଣନ୍ତୁ ଓ ନିଜ ଉତ୍ତର ଭାବି ରଖନ୍ତୁ...</div>
          <div class="prompt-wave">
            <div class="wave-bar" style="height:14px;"></div>
            <div class="wave-bar" style="height:26px;"></div>
            <div class="wave-bar" style="height:18px;"></div>
            <div class="wave-bar" style="height:30px;"></div>
            <div class="wave-bar" style="height:20px;"></div>
            <div class="wave-bar" style="height:12px;"></div>
          </div>
        </div>"""
    elif mode == "think":
        circ = 2 * 3.14159 * 34
        dash_offset = circ * (1.0 - countdown / 3.0)
        bottom_html = f"""
        <div class="timer-card">
          <div class="timer-left">
            <div class="timer-heading">ନିଜ ସଠିକ୍ ଉତ୍ତର ବାଛନ୍ତୁ!</div>
            <div class="timer-sub">କ • ଖ • ଗ • ଘ ମଧ୍ୟରୁ ସଠିକ୍ ବିକଳ୍ପଟି କ’ଣ ହେବ ଭାବନ୍ତୁ</div>
          </div>
          <div class="timer-ring-wrap">
            <div class="timer-circle">
              <svg width="82" height="82" viewBox="0 0 82 82">
                <circle cx="41" cy="41" r="34" fill="none" stroke="rgba(251,191,36,0.2)" stroke-width="7"/>
                <circle cx="41" cy="41" r="34" fill="none" stroke="#FBBF24" stroke-width="7"
                        stroke-linecap="round"
                        stroke-dasharray="{circ:.2f}" stroke-dashoffset="{dash_offset:.2f}"/>
              </svg>
              <div class="timer-num">{to_odia_num(countdown)}</div>
            </div>
          </div>
        </div>"""
    else:
        ans_val = html.escape(q["options"][ans_key])
        exp_text = html.escape(q["explanation"])
        bottom_html = f"""
        <div class="exp-card">
          <div class="exp-header">
            <div class="exp-title">★ ଶିକ୍ଷକଙ୍କ ବ୍ୟାଖ୍ୟା</div>
            <div class="ans-tag">ସଠିକ୍ ଉତ୍ତର: {ans_key}) {ans_val}</div>
          </div>
          <div class="exp-body">{exp_text}</div>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="or">
<head><meta charset="UTF-8"><style>{SHARED_CSS}</style></head>
<body>
<div class="canvas">
  <div class="top-stripe"></div>
  <header class="header">
    <div class="header-left">
      <div class="chapter-pill">ଦଶମ ଶ୍ରେଣୀ • ପ୍ରଥମ ପଦ୍ୟ</div>
      <div>
        <div class="header-title">ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ</div>
        <div class="header-sub">କାନ୍ତକବି ଲକ୍ଷ୍ମୀକାନ୍ତ ମହାପାତ୍ର • ଓଡ଼ିଶା ରାଜ୍ୟ ସଙ୍ଗୀତ</div>
      </div>
    </div>
    <div class="header-right">
      <div class="teacher-pill">
        <div class="teacher-avatar">ଶି</div>
        <div class="teacher-info">
          <span class="teacher-role">ଶିକ୍ଷକ</span>
          <span class="teacher-name">ରୋଶନ ବାରିକ</span>
        </div>
      </div>
      <div class="counter-pill">ପ୍ରଶ୍ନ {odia_id} / {odia_total}</div>
    </div>
  </header>
  <div class="progress-track">
    <div class="progress-fill" style="width: {pct:.2f}%;"></div>
  </div>
  <main class="main">
    <div class="q-card">
      <div class="q-meta-row">
        <div class="q-badges">
          <span class="q-badge">ପ୍ରଶ୍ନ {odia_id}</span>
          {bonus_html}
        </div>
        {status_html}
      </div>
      <div class="{q_class}">{html.escape(q['question'])}</div>
    </div>
    <div class="options-grid">
      {opts_html}
    </div>
    <div class="bottom-zone">
      {bottom_html}
    </div>
  </main>
  <footer class="footer">
    <div><strong>ବନ୍ଦେ ଉତ୍କଳ ଜନନୀ</strong> — ୫୦ଟି MCQ ଓ ସଠିକ୍ ବ୍ୟାଖ୍ୟା</div>
    <div>ପ୍ରସ୍ତୁତକର୍ତ୍ତା: Roshan Barik (ରୋଶନ ବାରିକ)</div>
  </footer>
</div>
</body></html>"""


def main():
    t0 = time.time()
    jobs = [("intro.png", build_intro_html())]
    for q in MCQS:
        qid = q["id"]
        jobs.append((f"q{qid:02d}_ask.png", build_question_html(q, "ask")))
        jobs.append((f"q{qid:02d}_t3.png", build_question_html(q, "think", 3)))
        jobs.append((f"q{qid:02d}_t2.png", build_question_html(q, "think", 2)))
        jobs.append((f"q{qid:02d}_t1.png", build_question_html(q, "think", 1)))
        jobs.append((f"q{qid:02d}_ans.png", build_question_html(q, "ans")))
    jobs.append(("outro.png", build_outro_html()))

    print(f"Rendering {len(jobs)} slides at 1280x720 with Chromium + Noto Sans Oriya...", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        for idx, (fname, content) in enumerate(jobs, 1):
            out = os.path.join(SLIDES_DIR, fname)
            page.set_content(content, wait_until="domcontentloaded")
            page.screenshot(path=out, type="png")
            if idx % 25 == 0 or idx == 1 or idx == len(jobs):
                print(f"  [{idx}/{len(jobs)}] {fname} ({time.time()-t0:.1f}s)", flush=True)
        browser.close()
    print(f"DONE rendering {len(jobs)} slides in {time.time()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
