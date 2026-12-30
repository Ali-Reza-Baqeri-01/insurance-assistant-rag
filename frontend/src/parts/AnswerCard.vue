<script setup lang="ts">
import type { Answer, Source } from "../lib/api";
import { excerpt } from "../lib/format";
import { TONES } from "../lib/tones";
import AppIcon from "./AppIcon.vue";
import MarkedText from "./MarkedText.vue";
import PlanView from "./PlanView.vue";

defineProps<{ answer: Answer }>();
const emit = defineEmits<{ open: [source: Source, step?: string] }>();

const MADE_BY = {
  code: "Calculated by the app, not by AI",
  ai: "Written by AI and checked by code",
  person: "Written by our team",
};
const READ = {
  quick: "It read the summaries and the rules closest to your question.",
  full: "The first look was not enough, so it read all your documents.",
};
</script>

<template>
  <div class="flex flex-col gap-3.5">
    <div class="flex items-center gap-3">
      <span class="grid size-11 flex-none place-items-center rounded-full" :class="TONES[answer.tone]"><AppIcon :name="answer.tone" :size="22" /></span>
      <h3 class="heading">{{ answer.title }}</h3>
    </div>
    <p class="wrap-anywhere">{{ answer.text }}</p>
    <PlanView v-if="answer.plan" :plan="answer.plan" @open="(source, step) => emit('open', source, step)" />
    <button v-for="source in answer.sources" :key="source.ref" type="button" class="flex gap-3 rounded-2xl bg-calm px-4.5 py-3.5 text-left hover:bg-yes/60" @click="emit('open', source)">
      <AppIcon :name="source.document === 'insurance' ? source.topic : source.document" class="mt-0.5 text-brand" />
      <span>
        <span class="block text-sm font-bold text-soft">{{ source.label }}: {{ source.title }}</span>
        <span v-if="source.why" class="block font-semibold">{{ source.why }}</span>
        <span :class="{ 'text-[15px] text-soft': source.why }"><MarkedText :text="excerpt(source.text, source.marks)" :marks="source.marks" /></span>
      </span>
    </button>
    <p v-if="!['help', 'failed'].includes(answer.kind)" class="text-[13px] text-soft">{{ MADE_BY[answer.made_by] }}<template v-if="answer.depth">. {{ READ[answer.depth] }}</template></p>
  </div>
</template>
