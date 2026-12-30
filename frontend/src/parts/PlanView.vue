<script setup lang="ts">
import type { Plan, Source } from "../lib/api";
import AppIcon from "./AppIcon.vue";

defineProps<{ plan: Plan }>();
const emit = defineEmits<{ open: [source: Source, step: string] }>();
</script>

<template>
  <dl class="rounded-2xl bg-calm px-4.5 py-3">
    <div v-for="line in plan.lines" :key="line.label" class="flex justify-between gap-4 py-1" :class="line.is_total ? 'font-extrabold' : 'font-medium'">
      <dt>{{ line.label }}</dt>
      <dd class="tabular-nums">{{ line.value }}</dd>
    </div>
  </dl>
  <ol>
    <li v-for="(step, index) in plan.steps" :key="step.key" class="relative flex gap-3.5 pb-4 last:pb-0">
      <span v-if="index < plan.steps.length - 1" aria-hidden="true" class="absolute top-7 bottom-0 left-3.5 w-0.5 bg-[#cfe0dd]" />
      <span aria-hidden="true" class="relative grid size-7.5 flex-none place-items-center rounded-full bg-brand text-sm font-extrabold text-white">{{ index + 1 }}</span>
      <div class="min-w-0 pt-0.5">
        <h4 class="font-bold">{{ step.title }}</h4>
        <p class="text-[15px] text-soft">{{ step.text }}</p>
        <ul v-if="step.bring?.length" class="mt-1.5 flex flex-wrap gap-1.5">
          <li v-for="paper in step.bring" :key="paper" class="rounded-[10px] bg-limit px-2.5 py-0.5 text-sm font-semibold text-limit-ink">{{ paper }}</li>
        </ul>
        <div class="flex flex-wrap gap-x-5">
          <button v-for="source in step.sources" :key="source.ref" type="button" class="flex min-h-11 items-center gap-1.5 text-left text-sm font-semibold text-brand hover:underline" @click="emit('open', source, step.key)">
            <AppIcon :name="source.document" :size="17" />{{ source.label }}
          </button>
        </div>
      </div>
    </li>
  </ol>
</template>
