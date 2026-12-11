<template>
  <!-- 全站水墨山水意境画卷底图：纯矢量滤镜，轻若无物 -->
  <div class="pointer-events-none fixed inset-0 z-0 overflow-hidden select-none" aria-hidden="true">
    <!-- 顶部右上角淡墨晕染与飞鸿 -->
    <svg
      class="absolute top-0 right-0 w-[680px] max-w-[92vw] h-[340px] opacity-[0.34] dark:opacity-[0.26] transition-opacity duration-500"
      viewBox="0 0 800 380"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <filter id="ink-wash-soft" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="16" />
        </filter>
        <filter id="ink-wash-mist" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="24" />
        </filter>
        <linearGradient id="mtn-far" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.22" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
        </linearGradient>
        <linearGradient id="mtn-mid" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.32" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
        </linearGradient>
        <linearGradient id="sun-wash" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#B53526" stop-opacity="0.24" />
          <stop offset="100%" stop-color="#B53526" stop-opacity="0" />
        </linearGradient>
      </defs>

      <!-- 远日/淡朱砂月晕 -->
      <circle cx="620" cy="88" r="44" fill="url(#sun-wash)" />

      <!-- 远山层一（青黛淡墨） -->
      <path
        d="M120 260 C210 170, 290 140, 380 185 C460 225, 520 115, 625 145 C700 165, 750 120, 820 155 L820 380 L120 380 Z"
        fill="url(#mtn-far)"
        class="text-[var(--celadon)]"
      />

      <!-- 烟云留白带 -->
      <ellipse
        cx="520"
        cy="215"
        rx="240"
        ry="28"
        fill="var(--bg-paper)"
        filter="url(#ink-wash-mist)"
        class="ink-mist"
      />

      <!-- 近山层二（松烟淡墨） -->
      <path
        d="M280 310 C370 230, 440 245, 515 190 C585 138, 665 195, 735 162 C770 146, 795 158, 820 175 L820 380 L280 380 Z"
        fill="url(#mtn-mid)"
        class="text-[var(--ink-primary)]"
      />

      <!-- 飞鸿剪影（呼应「应似飞鸿踏雪泥」） -->
      <g class="ink-birds text-[var(--ink-primary)]" stroke="currentColor" stroke-linecap="round" fill="none">
        <path d="M476 92 Q484 84 492 91 Q500 84 508 93" stroke-width="1.5" opacity="0.65" />
        <path d="M518 76 Q524 70 530 75 Q536 70 542 77" stroke-width="1.25" opacity="0.52" />
        <path d="M446 108 Q451 103 456 107 Q461 103 466 109" stroke-width="1.1" opacity="0.42" />
      </g>

      <!-- 墨晕柔边 -->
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

    <!-- 页面底部左角极淡远岫水墨 -->
    <svg
      class="absolute bottom-0 left-0 w-[560px] max-w-[85vw] h-[220px] opacity-[0.22] dark:opacity-[0.16]"
      viewBox="0 0 640 240"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="mtn-bottom" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="currentColor" stop-opacity="0.28" />
          <stop offset="100%" stop-color="currentColor" stop-opacity="0.02" />
        </linearGradient>
      </defs>
      <path
        d="M-20 155 C60 110, 130 140, 210 100 C290 60, 355 125, 445 148 C515 166, 565 188, 620 240 L-20 240 Z"
        fill="url(#mtn-bottom)"
        class="text-[var(--ink-primary)]"
      />
    </svg>
  </div>
</template>
