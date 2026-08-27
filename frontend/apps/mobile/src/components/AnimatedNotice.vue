<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{ text: string }>();
const regularHopDuration = 520;
const dampingHopLimit = 2;
const characters = computed(() => Array.from(props.text));
const lineDuration = computed(() => `${Math.min(1500, 520 + characters.value.length * 38)}ms`);
const characterExitDelays = computed(() => {
  const delays = new Array<number>(characters.value.length);
  let elapsed = 0;

  for (let index = characters.value.length - 1; index >= 0; index -= 1) {
    delays[index] = elapsed;
    const characterCode = characters.value[index]?.codePointAt(0) ?? 0;
    const intervalSeed = ((characterCode * 1103515245) ^ ((index + 1) * 12345)) >>> 0;
    elapsed += 190 + (intervalSeed % 141);
  }

  return delays;
});
const lastCharacterExitDelay = computed(() => characterExitDelays.value[0] ?? 0);
const lineExitDelay = computed(() => `${lastCharacterExitDelay.value}ms`);

function motionUnit(index: number, salt: number) {
  const characterCode = characters.value[index]?.codePointAt(0) ?? 0;
  const motionSeed = ((characterCode * 1664525) + ((index + 1) * 1013904223)) >>> 0;
  return (((motionSeed ^ (salt * 2654435761)) >>> 0) % 1000) / 999;
}

function slowHopDuration(index: number) {
  return 640 + Math.round(motionUnit(index, 7) * 100);
}

function exitMotionDuration(index: number) {
  const hopCount = characters.value.length - index;
  const dampingHopCount = Math.min(hopCount, dampingHopLimit);
  const normalHopCount = hopCount - dampingHopCount;
  return normalHopCount * regularHopDuration + dampingHopCount * slowHopDuration(index);
}

const lineExitDuration = computed(() => `${exitMotionDuration(0)}ms`);
const exitDuration = computed(() => `${lastCharacterExitDelay.value + exitMotionDuration(0)}ms`);
const characterJumpHeights = computed(() => {
  const characterCount = characters.value.length;
  const rankedCharacters = characters.value
    .map((character, index) => ({
      index,
      score: ((character.codePointAt(0) ?? 0) * 1013904223 + (index + 1) * 2654435761) >>> 0,
    }))
    .sort((left, right) => left.score - right.score || left.index - right.index);
  const heights = new Array<number>(characterCount);

  rankedCharacters.forEach(({ index }, rank) => {
    heights[index] = characterCount <= 1
      ? 5.8
      : 4.5 + (rank / (characterCount - 1)) * 3.5;
  });

  return heights;
});

function characterStyle(index: number) {
  const charactersToExit = characters.value.length - index;
  const jumpHeight = characterJumpHeights.value[index] ?? 5.8;
  const exitDelay = characterExitDelays.value[index] ?? 0;
  const takeoffSink = .55 + motionUnit(index, 1) * .65;
  const landingSink = 1.3 + motionUnit(index, 2) * .9;
  const takeoffScale = .94 + motionUnit(index, 3) * .035;
  const landingScale = .89 + motionUnit(index, 4) * .05;
  const dampedHeight = 1.1 + motionUnit(index, 5) * 1.1;
  const hopEasings = [
    'cubic-bezier(.42,0,.28,1)',
    'cubic-bezier(.38,.02,.3,1)',
    'cubic-bezier(.46,0,.32,1)',
    'cubic-bezier(.4,.01,.25,1)',
  ];
  const hopEasing = hopEasings[Math.floor(motionUnit(index, 6) * hopEasings.length)] ?? hopEasings[0];
  const dampingHopCount = Math.min(charactersToExit, dampingHopLimit);
  const normalHopCount = charactersToExit - dampingHopCount;
  const normalMotionDuration = normalHopCount * regularHopDuration;
  const slowDuration = slowHopDuration(index);
  const dampingMotionDuration = dampingHopCount * slowDuration;
  const totalMotionDuration = normalMotionDuration + dampingMotionDuration;
  const dampingDelay = exitDelay + normalMotionDuration;
  const dampingStartProgress = normalHopCount / charactersToExit;
  const dampingStartTime = totalMotionDuration === 0 ? 0 : normalMotionDuration / totalMotionDuration;
  const motionEasing = normalHopCount === 0
    ? 'linear'
    : `linear(0 0%, ${dampingStartProgress.toFixed(4)} ${(dampingStartTime * 100).toFixed(2)}%, 1 100%)`;

  return {
    '--character-delay': `${index === 0 ? 0 : 220 + (index - 1) * 26}ms`,
    '--character-exit-delay': `${exitDelay}ms`,
    '--character-exit-duration': `${totalMotionDuration}ms`,
    '--character-exit-distance': `${charactersToExit}em`,
    '--character-jump-height': `-${jumpHeight.toFixed(2)}px`,
    '--current-jump-height': `-${jumpHeight.toFixed(2)}px`,
    '--character-damped-jump-height': `-${dampedHeight.toFixed(2)}px`,
    '--character-takeoff-sink': `${takeoffSink.toFixed(2)}px`,
    '--character-landing-sink': `${landingSink.toFixed(2)}px`,
    '--character-takeoff-scale': takeoffScale.toFixed(3),
    '--character-landing-scale': landingScale.toFixed(3),
    '--character-hop-easing': hopEasing,
    '--character-motion-easing': motionEasing,
    '--character-normal-hop-duration': `${regularHopDuration}ms`,
    '--character-slow-hop-duration': `${slowDuration}ms`,
    '--character-damping-hop-count': dampingHopCount,
    '--character-damping-delay': `${dampingDelay}ms`,
    '--character-damping-duration': `${dampingMotionDuration}ms`,
  };
}

const lineExitEasing = computed(() => String(characterStyle(0)['--character-motion-easing'] ?? 'linear'));
</script>

<template>
  <p
    class="login-notice animated-notice"
    role="status"
    :style="{
      '--notice-line-duration': lineDuration,
      '--notice-exit-duration': exitDuration,
      '--notice-line-exit-delay': lineExitDelay,
      '--notice-line-exit-duration': lineExitDuration,
      '--notice-line-exit-easing': lineExitEasing,
    }"
  >
    <span class="notice-accessible">{{ text }}</span>
    <span class="notice-characters" aria-hidden="true">
      <span
        v-for="(character, index) in characters"
        :key="`${index}-${character}`"
        class="notice-character"
        :class="{
          'is-leading': index === 0,
          'is-first-exit': index === characters.length - 1,
        }"
        :style="characterStyle(index)"
      ><span class="notice-character-glyph">{{ character === ' ' ? '\u00a0' : character }}</span></span>
    </span>
    <span class="notice-line" aria-hidden="true"></span>
  </p>
</template>

<style scoped>
@property --current-jump-height {
  syntax: '<length>';
  inherits: true;
  initial-value: -6px;
}

.animated-notice.login-notice {
  width: max-content;
  max-width: calc(100% - 56px);
  padding: 0 2px 8px;
  border-radius: 0;
  color: #675a51;
  background: transparent;
  box-shadow: none;
  line-height: 18px;
  white-space: normal;
}

.notice-characters {
  position: relative;
  display: flex;
  min-height: 32px;
  align-items: flex-end;
  justify-content: center;
  clip-path: inset(-12px 0 -12px -12px);
}

.notice-characters::after {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 1px;
  height: 1em;
  background: transparent;
  box-shadow: -2px 0 5px rgb(103 90 81 / .22);
  content: '';
  opacity: 0;
}

.notice-character {
  display: inline-block;
  color: #171717;
  opacity: 0;
  transform-origin: 50% 100%;
  animation: notice-wave 480ms cubic-bezier(.22,.82,.32,1) var(--character-delay) forwards;
  will-change: transform, color, opacity;
}

.notice-character.is-leading {
  animation-name: notice-leading-jump;
  animation-duration: 560ms;
}

.notice-line {
  position: absolute;
  right: 2px;
  bottom: 2px;
  left: 2px;
  height: 1px;
  overflow: hidden;
  background: #d8d0ca;
}

.notice-line::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, #d94a0b 0%, #e16935 78%, rgb(217 74 11 / .18) 100%);
  content: '';
  transform: scaleX(0);
  transform-origin: left center;
  animation: notice-line-travel var(--notice-line-duration) cubic-bezier(.22,.76,.28,1) 440ms forwards;
}

.notice-accessible {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

.animated-notice.notice-fade-leave-active {
  opacity: 1;
  transition: none;
  animation: notice-shell-leave var(--notice-exit-duration) linear forwards;
}

.animated-notice.notice-fade-leave-to {
  opacity: 1;
}

.animated-notice.notice-fade-leave-active .notice-character,
.animated-notice.notice-fade-leave-active .notice-character.is-leading {
  color: #675a51;
  opacity: 1;
  animation: notice-character-exit var(--character-exit-duration) var(--character-motion-easing) var(--character-exit-delay) forwards;
}

.animated-notice.notice-fade-leave-active .notice-character.is-first-exit {
  animation: notice-character-exit var(--character-exit-duration) var(--character-motion-easing) 0ms forwards;
}

.animated-notice.notice-fade-leave-active .notice-characters::after {
  opacity: 1;
}

.animated-notice.notice-fade-leave-active .notice-character-glyph {
  position: relative;
  display: inline-block;
  animation:
    notice-jump-damping var(--character-damping-duration) ease-out var(--character-damping-delay) forwards,
    notice-exit-hop var(--character-normal-hop-duration) var(--character-hop-easing) var(--character-exit-delay) infinite,
    notice-exit-hop var(--character-slow-hop-duration) ease-out var(--character-damping-delay) var(--character-damping-hop-count);
}

.animated-notice.notice-fade-leave-active .notice-line {
  background: linear-gradient(90deg, #d94a0b 0%, #e16935 72%, #d94a0b 100%);
  transform-origin: right center;
  animation: notice-line-roll var(--notice-line-exit-duration) var(--notice-line-exit-easing) var(--notice-line-exit-delay) forwards;
}

.animated-notice.notice-fade-leave-active .notice-line::after {
  opacity: 0;
  animation: none;
}

@keyframes notice-leading-jump {
  0% { color: #171717; opacity: 0; transform: translateY(0); }
  12% { color: #171717; opacity: 1; transform: translateY(0); }
  46% { color: #171717; transform: translateY(-8px); }
  80% { color: #d94a0b; transform: translateY(0); }
  100% { color: #675a51; opacity: 1; transform: translateY(0); }
}

@keyframes notice-wave {
  0% { color: #171717; opacity: 0; transform: translateY(2px); }
  24% { opacity: 1; transform: translateY(-2.5px); }
  56% { color: #d94a0b; transform: translateY(1px); }
  76% { color: #d94a0b; transform: translateY(-.5px); }
  100% { color: #675a51; opacity: 1; transform: translateY(0); }
}

@keyframes notice-line-travel {
  0% { opacity: 1; transform: scaleX(0); }
  72% { opacity: 1; transform: scaleX(1); }
  88% { opacity: 1; transform: scaleX(1); }
  100% { opacity: 0; transform: scaleX(1); }
}

@keyframes notice-character-exit {
  0% { color: #675a51; opacity: 1; transform: translate(0, 0); }
  1% { color: #d94a0b; opacity: 1; transform: translateX(0); }
  99% { color: #d94a0b; opacity: 1; transform: translateX(var(--character-exit-distance)); }
  100% { color: #d94a0b; opacity: 1; transform: translateX(var(--character-exit-distance)); }
}

@keyframes notice-exit-hop {
  0% { opacity: 1; transform: translateY(0) scaleY(1); }
  12% { opacity: 1; transform: translateY(var(--character-takeoff-sink)) scaleY(var(--character-takeoff-scale)); }
  46% { opacity: 1; transform: translateY(var(--current-jump-height)) scaleY(1.02); }
  80% { opacity: 1; transform: translateY(var(--character-landing-sink)) scaleY(var(--character-landing-scale)); }
  100% { opacity: 1; transform: translateY(0) scaleY(1); }
}

@keyframes notice-jump-damping {
  from { --current-jump-height: var(--character-jump-height); }
  to { --current-jump-height: var(--character-damped-jump-height); }
}

@keyframes notice-line-roll {
  0% { opacity: 1; transform: scaleX(1); }
  100% { opacity: 0; transform: scaleX(0); }
}

@keyframes notice-shell-leave {
  0%, 100% { opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
  .notice-character {
    color: #675a51;
    opacity: 1;
    animation: none;
    transform: none;
  }

  .animated-notice.notice-fade-leave-active,
  .animated-notice.notice-fade-leave-active .notice-character,
  .animated-notice.notice-fade-leave-active .notice-line {
    animation: none;
  }

  .notice-line::after {
    animation: none;
    opacity: 0;
  }
}
</style>
