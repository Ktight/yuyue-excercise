<script setup lang="ts">
/* global HTMLDivElement */
import { PhCaretLeft, PhCaretRight, PhImages } from '@phosphor-icons/vue';
import { ref } from 'vue';

export interface CarouselItem {
  src: string;
  alt: string;
  kind?: 'image' | 'video';
  caption?: string;
}

const props = withDefaults(
  defineProps<{
    items: CarouselItem[];
    label?: string;
    compact?: boolean;
  }>(),
  {
    label: '图片',
    compact: false,
  },
);

const current = ref(0);
const track = ref<HTMLDivElement>();

function moveTo(index: number) {
  const next = Math.max(0, Math.min(props.items.length - 1, index));
  const element = track.value;
  if (!element) return;
  element.scrollTo({ left: element.clientWidth * next, behavior: 'smooth' });
  current.value = next;
}

function updateCurrent() {
  const element = track.value;
  if (!element) return;
  current.value = Math.max(
    0,
    Math.min(
      props.items.length - 1,
      Math.round(element.scrollLeft / Math.max(element.clientWidth, 1)),
    ),
  );
}
</script>

<template>
  <section
    class="media-carousel"
    :class="{ 'media-carousel--compact': compact }"
    :aria-label="label"
  >
    <div ref="track" class="media-carousel-track" @scroll.passive="updateCurrent">
      <figure v-for="(item, index) in items" :key="item.src">
        <video
          v-if="item.kind === 'video'"
          :src="item.src"
          :aria-label="item.alt"
          controls
          playsinline
          preload="metadata"
        />
        <img v-else :src="item.src" :alt="item.alt" />
        <figcaption v-if="item.caption">{{ item.caption }}</figcaption>
        <span>{{ index + 1 }}/{{ items.length }}</span>
      </figure>
    </div>
    <template v-if="items.length > 1">
      <button
        class="carousel-arrow carousel-arrow--left"
        type="button"
        :disabled="current === 0"
        aria-label="上一张"
        @click="moveTo(current - 1)"
      >
        <PhCaretLeft :size="18" />
      </button>
      <button
        class="carousel-arrow carousel-arrow--right"
        type="button"
        :disabled="current === items.length - 1"
        aria-label="下一张"
        @click="moveTo(current + 1)"
      >
        <PhCaretRight :size="18" />
      </button>
      <div class="carousel-dots">
        <button
          v-for="(item, index) in items"
          :key="item.src"
          type="button"
          :class="{ 'is-active': index === current }"
          :aria-label="`查看第${index + 1}张`"
          @click="moveTo(index)"
        />
      </div>
    </template>
    <div v-else class="carousel-single-label"><PhImages :size="15" />1 张图片</div>
  </section>
</template>
