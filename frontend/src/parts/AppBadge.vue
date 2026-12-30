<script setup lang="ts">
import { TONES, type Tone } from "../lib/tones";

defineProps<{ tone: Tone }>();
</script>

<template>
  <span class="flex-none rounded-[10px] px-2.5 py-0.5 text-[13px] leading-5 font-bold" :class="TONES[tone]"><slot /></span>
</template>
