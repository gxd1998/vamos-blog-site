<template>
  <!-- 四时画卷动态水墨底图：根据当前画卷切换四季水墨意境 / 自定义壁纸 + 轻量氛围微动效 -->
  <div class="pointer-events-none fixed inset-0 z-0 overflow-hidden select-none" aria-hidden="true">
    <!-- 自定义壁纸层（仅当自定义画卷上传了壁纸时渲染） -->
    <div
      v-if="activeTheme.wallpaperUrl"
      class="absolute inset-0 bg-cover bg-center bg-no-repeat transition-opacity duration-500"
      :style="{
        backgroundImage: `url(${activeTheme.wallpaperUrl})`,
        opacity: activeTheme.wallpaperOpacity,
      }"
    />

    <!-- 春 · 烟雨竹影 -->
    <svg
      v-if="activeTheme.key === 'spring'"
      class="absolute top-0 right-0 w-[680px] max-w-[94vw] h-[360px] opacity-[0.38] transition-opacity duration-500"
      viewBox="0 0 800 380"
      fill="none"
    >
      <circle cx="620" cy="86" r="46" fill="var(--seal-red)" opacity="0.18" />
      <path
        d="M110 280 C215 175, 315 150, 415 200 C505 245, 585 120, 685 152 C745 172, 785 138, 820 162 L820 380 L110 380 Z"
        fill="var(--celadon)"
        opacity="0.22"
      />
      <g stroke="var(--celadon)" stroke-linecap="round" opacity="0.48">
        <path d="M715 365 Q708 240 722 108" stroke-width="4" />
        <path d="M752 365 Q744 260 758 152" stroke-width="2.5" />
        <path d="M715 208 Q674 184 648 194" stroke-width="2" />
        <path d="M719 162 Q684 136 660 144" stroke-width="2" />
        <path d="M722 132 Q756 112 782 122" stroke-width="1.8" />
      </g>
    </svg>

    <!-- 夏 · 荷风清漪 -->
    <svg
      v-else-if="activeTheme.key === 'summer'"
      class="absolute top-0 right-0 w-[680px] max-w-[94vw] h-[360px] opacity-[0.36] transition-opacity duration-500"
      viewBox="0 0 800 380"
      fill="none"
    >
      <ellipse cx="620" cy="242" rx="158" ry="30" stroke="var(--celadon)" stroke-width="1.2" opacity="0.32" />
      <ellipse cx="620" cy="242" rx="98" ry="18" stroke="var(--celadon)" stroke-width="1" opacity="0.42" />
      <path
        d="M150 288 C255 215, 355 190, 465 225 C565 260, 645 142, 748 168 L820 185 L820 380 L150 380 Z"
        fill="var(--celadon)"
        opacity="0.18"
      />
      <ellipse cx="696" cy="224" rx="48" ry="16" fill="var(--celadon)" opacity="0.32" />
      <path d="M668 188 C674 166, 686 166, 690 188 C682 194, 674 194, 668 188 Z" fill="var(--seal-red)" opacity="0.54" />
      <path d="M686 188 C694 170, 704 174, 704 190 C696 194, 690 192, 686 188 Z" fill="var(--seal-red)" opacity="0.36" />
    </svg>

    <!-- 冬 · 踏雪寻梅 -->
    <svg
      v-else-if="activeTheme.key === 'winter'"
      class="absolute top-0 right-0 w-[680px] max-w-[94vw] h-[360px] opacity-[0.42] transition-opacity duration-500"
      viewBox="0 0 800 380"
      fill="none"
    >
      <circle cx="612" cy="86" r="42" fill="var(--seal-red)" opacity="0.18" />
      <path
        d="M100 292 C210 182, 310 165, 405 215 C515 265, 585 110, 695 145 C750 162, 785 135, 820 155 L820 380 L100 380 Z"
        fill="var(--celadon)"
        opacity="0.22"
      />
      <path
        d="M800 90 C740 120, 695 132, 635 162 C600 178, 575 182, 545 198"
        stroke="var(--ink-primary)"
        stroke-width="2.4"
        stroke-linecap="round"
        opacity="0.45"
      />
      <path
        d="M695 132 C672 108, 654 102, 634 94"
        stroke="var(--ink-primary)"
        stroke-width="1.6"
        stroke-linecap="round"
        opacity="0.38"
      />
      <circle cx="640" cy="96" r="4.6" fill="var(--seal-red)" opacity="0.82" />
      <circle cx="674" cy="116" r="3.8" fill="var(--seal-red)" opacity="0.72" />
      <circle cx="614" cy="172" r="5" fill="var(--seal-red)" opacity="0.78" />
      <circle cx="562" cy="190" r="3.5" fill="var(--seal-red)" opacity="0.68" />
      <circle cx="722" cy="126" r="4" fill="var(--seal-red)" opacity="0.7" />
    </svg>

    <!-- 秋 · 霜林飞鸿 / 夜 · 松烟徽墨 / 自定义无壁纸兜底 -->
    <svg
      v-else-if="!activeTheme.wallpaperUrl"
      class="absolute top-0 right-0 w-[680px] max-w-[94vw] h-[340px] opacity-[0.34] dark:opacity-[0.26] transition-opacity duration-500"
      viewBox="0 0 800 380"
      fill="none"
    >
      <defs>
        <filter id="ink-wash-soft" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="16" />
        </filter>
        <filter id="ink-wash-mist" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="24" />
        </filter>
        <linearGradient id="mtn-far" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.24" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
        </linearGradient>
        <linearGradient id="mtn-mid" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.32" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
        </linearGradient>
      </defs>

      <circle cx="620" cy="88" r="44" fill="var(--seal-red)" opacity="0.2" />
      <path
        d="M120 260 C210 170, 290 140, 380 185 C460 225, 520 115, 625 145 C700 165, 750 120, 820 155 L820 380 L120 380 Z"
        fill="url(#mtn-far)"
        class="text-[var(--celadon)]"
      />
      <ellipse
        cx="520"
        cy="215"
        rx="240"
        ry="28"
        fill="var(--bg-paper)"
        filter="url(#ink-wash-mist)"
        class="ink-mist"
      />
      <path
        d="M280 310 C370 230, 440 245, 515 190 C585 138, 665 195, 735 162 C770 146, 795 158, 820 175 L820 380 L280 380 Z"
        fill="url(#mtn-mid)"
        class="text-[var(--ink-primary)]"
      />
      <g class="ink-birds text-[var(--ink-primary)]" stroke="currentColor" stroke-linecap="round" fill="none">
        <path d="M476 92 Q484 84 492 91 Q500 84 508 93" stroke-width="1.5" opacity="0.65" />
        <path d="M518 76 Q524 70 530 75 Q536 70 542 77" stroke-width="1.25" opacity="0.52" />
        <path d="M446 108 Q451 103 456 107 Q461 103 466 109" stroke-width="1.1" opacity="0.42" />
      </g>
      <ellipse
        cx="690"
        cy="285"
        rx="180"
        ry="42"
        fill="var(--bg-paper)"
        filter="url(#ink-wash-soft)"
        class="ink-mist-slow"
      />
    </svg>

    <!-- 页面左下角淡远岫 -->
    <svg
      v-if="!activeTheme.wallpaperUrl"
      class="absolute bottom-0 left-0 w-[540px] max-w-[84vw] h-[210px] opacity-[0.20] dark:opacity-[0.14]"
      viewBox="0 0 640 240"
      fill="none"
    >
      <path
        d="M-20 155 C60 110, 130 140, 210 100 C290 60, 355 125, 445 148 C515 166, 565 188, 620 240 L-20 240 Z"
        fill="var(--ink-primary)"
        opacity="0.22"
      />
    </svg>

    <!-- 轻量四时氛围微动效（可一键关闭） -->
    <template v-if="fxEnabled && activeTheme.fx !== 'none'">
      <template v-if="activeTheme.fx === 'snow'">
        <span
          v-for="(f, i) in snowFlakes"
          :key="`snow-${i}`"
          class="absolute top-0 rounded-full season-fall"
          :style="{
            left: f.left,
            width: `${f.size}px`,
            height: `${f.size}px`,
            background: 'rgba(120, 140, 164, 0.42)',
            animationDuration: f.dur,
            animationDelay: f.delay,
          }"
        />
      </template>

      <template v-else-if="activeTheme.fx === 'rain'">
        <span
          v-for="(r, i) in rainDrops"
          :key="`rain-${i}`"
          class="absolute top-0 season-rain"
          :style="{
            left: r.left,
            width: '1px',
            height: '26px',
            background: 'linear-gradient(180deg, transparent, var(--celadon))',
            animationDuration: r.dur,
            animationDelay: r.delay,
          }"
        />
      </template>

      <template v-else-if="activeTheme.fx === 'leaf'">
        <span
          v-for="(lf, i) in autumnLeaves"
          :key="`leaf-${i}`"
          class="absolute top-0 rounded-tl-full rounded-br-full season-fall"
          :style="{
            left: lf.left,
            width: '8px',
            height: '5px',
            background: 'var(--seal-red)',
            opacity: 0.48,
            animationDuration: lf.dur,
            animationDelay: lf.delay,
          }"
        />
      </template>

      <template v-else-if="activeTheme.fx === 'glow'">
        <span
          v-for="(g, i) in glowDots"
          :key="`glow-${i}`"
          class="absolute rounded-full season-glow"
          :style="{
            left: g.left,
            top: g.top,
            width: '4px',
            height: '4px',
            background: 'var(--seal-red)',
            boxShadow: '0 0 12px var(--seal-red)',
            animationDuration: g.dur,
            animationDelay: g.delay,
          }"
        />
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { activeTheme, fxEnabled } from '@/utils/theme'

const snowFlakes = [
  { left: '10%', dur: '11s', delay: '0s', size: 5 },
  { left: '26%', dur: '14s', delay: '-4s', size: 4 },
  { left: '46%', dur: '12s', delay: '-7s', size: 6 },
  { left: '66%', dur: '15s', delay: '-2s', size: 4 },
  { left: '82%', dur: '13s', delay: '-6s', size: 5 },
  { left: '93%', dur: '11.5s', delay: '-9s', size: 4 },
]

const rainDrops = [
  { left: '14%', dur: '2.6s', delay: '0s' },
  { left: '34%', dur: '3.0s', delay: '-1.1s' },
  { left: '56%', dur: '2.4s', delay: '-1.8s' },
  { left: '74%', dur: '2.8s', delay: '-0.5s' },
  { left: '89%', dur: '2.7s', delay: '-1.4s' },
]

const autumnLeaves = [
  { left: '18%', dur: '13s', delay: '0s' },
  { left: '52%', dur: '16s', delay: '-5s' },
  { left: '84%', dur: '14s', delay: '-8s' },
]

const glowDots = [
  { left: '18%', top: '24%', dur: '5.5s', delay: '0s' },
  { left: '72%', top: '18%', dur: '7s', delay: '-2s' },
  { left: '84%', top: '60%', dur: '6s', delay: '-1s' },
  { left: '38%', top: '72%', dur: '7.5s', delay: '-3.5s' },
]
</script>
