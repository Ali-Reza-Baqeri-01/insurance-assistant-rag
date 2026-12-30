<script setup lang="ts">
import { computed, ref } from "vue";
import type { Invoice } from "../lib/api";
import { euro, monthYear } from "../lib/format";

const props = defineProps<{ invoices: Invoice[] }>();
const emit = defineEmits<{ ask: [question: string] }>();

const MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];
const years = computed(() => [...new Set(props.invoices.map((invoice) => invoice.month.slice(0, 4)))]);
const chosenYear = ref<string>();
const chosenMonth = ref<string>();

const year = computed(() => chosenYear.value ?? years.value.at(-1) ?? "");
const own = computed(() => props.invoices.filter((invoice) => invoice.month.startsWith(year.value)));
const current = computed(() => own.value.find((invoice) => invoice.month === chosenMonth.value) ?? own.value.at(-1));

// The axis starts a little below the lowest price and is the same for each year, so years can be compared.
const lowest = computed(() => Math.min(...props.invoices.map((invoice) => invoice.cents)) - 200);
const highest = computed(() => Math.max(...props.invoices.map((invoice) => invoice.cents)) + 100);
const place = (invoice: Invoice) => ({
  x: ((Number(invoice.month.slice(5, 7)) - 0.5) / 12) * 100,
  y: 100 - ((invoice.cents - lowest.value) / (highest.value - lowest.value)) * 100,
});
// The price jumps on one day, so the line is made of steps.
const line = computed(() =>
  own.value.map(place).map(({ x, y }, index) => (index ? `H${x - 4.1}V${y}H${x}` : `M${x} ${y}`)).join(""),
);
const area = computed(() => {
  const points = own.value.map(place);
  return points.length ? `${line.value}V100H${points[0]!.x}Z` : "";
});
const dot = computed(() => (current.value ? place(current.value) : { x: 0, y: 0 }));
const change = computed(() => {
  const index = props.invoices.findIndex((invoice) => invoice.month === current.value?.month);
  if (index < 1) return "Your first invoice";
  const more = props.invoices[index]!.cents - props.invoices[index - 1]!.cents;
  if (!more) return "Same as the month before";
  return `${euro(Math.abs(more))} ${more > 0 ? "more" : "less"} than the month before`;
});
const inMonth = (index: number) => own.value.find((invoice) => Number(invoice.month.slice(5, 7)) === index + 1);

function pickYear(value: string) {
  chosenYear.value = value;
  chosenMonth.value = undefined;
}
</script>

<template>
  <section class="card p-5" aria-labelledby="invoices">
    <div class="flex flex-wrap items-start justify-between gap-2.5">
      <div>
        <h3 id="invoices" class="text-[15px] font-semibold text-soft">Invoices</h3>
        <p aria-live="polite">
          <span class="block text-[32px] leading-tight font-extrabold tracking-tight">{{ euro(current?.cents ?? 0) }}</span>
          <span class="text-soft">{{ current ? monthYear(current.month) : "" }}, paid</span>
        </p>
      </div>
      <div role="group" aria-label="Year" class="flex gap-1">
        <button v-for="value in years" :key="value" type="button" :aria-pressed="value === year" class="min-h-11 rounded-xl px-3.5 text-sm font-bold" :class="value === year ? 'bg-line' : 'hover:bg-page'" @click="pickYear(value)">{{ value }}</button>
      </div>
    </div>
    <div class="relative mt-3.5 h-36">
      <svg aria-hidden="true" class="absolute inset-0 size-full" viewBox="0 0 100 100" preserveAspectRatio="none">
        <path :d="area" class="fill-brand/15" />
        <path :d="line" fill="none" class="stroke-brand" stroke-width="3" stroke-linejoin="round" vector-effect="non-scaling-stroke" />
      </svg>
      <span aria-hidden="true" class="absolute inset-y-0 w-px bg-[#b9c6c3]" :style="{ left: `${dot.x}%` }" />
      <span aria-hidden="true" class="absolute size-4 -translate-1/2 rounded-full border-3 border-white bg-brand shadow-md" :style="{ left: `${dot.x}%`, top: `${dot.y}%` }" />
      <div class="absolute inset-0 -bottom-7 flex">
        <button v-for="(letter, index) in MONTHS" :key="index" type="button" :disabled="!inMonth(index)" :aria-pressed="inMonth(index)?.month === current?.month" :aria-label="inMonth(index) ? `${monthYear(inMonth(index)!.month)}: ${euro(inMonth(index)!.cents)}` : 'No invoice'" class="flex min-w-0 flex-1 items-end justify-center text-[13px]" :class="inMonth(index)?.month === current?.month ? 'font-extrabold' : inMonth(index) ? 'text-soft' : 'text-soft/50'" @click="chosenMonth = inMonth(index)?.month">{{ letter }}</button>
      </div>
    </div>
    <div class="mt-11 flex items-center justify-between gap-3 border-t border-line pt-3.5">
      <p>{{ change }}</p>
      <button type="button" class="min-h-11 flex-none rounded-xl bg-yes px-4 text-sm font-bold text-[#084f4f] hover:brightness-95" @click="emit('ask', 'Why did my price change?')">Ask why</button>
    </div>
  </section>
</template>
