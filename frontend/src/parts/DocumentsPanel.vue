<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import type { DocumentOut, Invoice, Me } from "../lib/api";
import { longDate, paragraphs } from "../lib/format";
import AppBadge from "./AppBadge.vue";
import AppIcon from "./AppIcon.vue";
import InvoiceChart from "./InvoiceChart.vue";

const props = defineProps<{ me: Me; documents: DocumentOut[]; invoices: Invoice[] }>();
const emit = defineEmits<{ ask: [question: string] }>();

const chosen = ref("insurance");
const topic = ref("Water");
const lit = ref("");
// Long rules show only their first paragraph, until somebody opens them.
const opened = ref(new Set<string>());

const paper = computed(() => props.documents.find((document) => document.id === chosen.value));
const section = computed(() => paper.value?.sections.find((one) => one.title === topic.value));
const rules = computed(() => paper.value?.rules.filter((rule) => rule.topic === topic.value) ?? []);

function choose(document: DocumentOut) {
  chosen.value = document.id;
  topic.value = document.sections[0]?.title ?? "";
}

/** "clause" for the contract, because its texts say "clause 3.2". */
const word = computed(() => ({ insurance: "clause", claims: "part", help: "part" })[chosen.value] ?? "rule");


/** Opens the document of a rule, and shows the rule. */
async function show(ref: string) {
  const document = props.documents.find((one) => ref.startsWith(`${one.id}:`));
  const rule = document?.rules.find((one) => one.ref === ref);
  if (!document || !rule) return;
  chosen.value = document.id;
  topic.value = rule.topic;
  lit.value = ref;
  opened.value.add(ref);
  await nextTick();
  const card = window.document.getElementById(`rule-${ref}`);
  if (card?.offsetParent) card.scrollIntoView({ block: "center" });
}
defineExpose({ show });
</script>

<template>
  <h2 class="heading">Your documents</h2>
  <div role="group" aria-label="Documents" class="grid grid-cols-3 gap-2 pt-3 pb-5 min-[520px]:grid-cols-4">
    <button v-for="document in documents" :key="document.id" type="button" :aria-pressed="document.id === chosen" class="flex min-h-21 flex-col items-start justify-between rounded-2xl border p-3 text-left text-sm leading-tight font-bold" :class="document.id === chosen ? 'border-brand bg-brand text-white' : 'border-line hover:shadow-card'" @click="choose(document)">
      <AppIcon :name="document.id" />{{ document.tab }}
    </button>
  </div>

  <template v-if="paper && chosen === 'insurance'">
    <section class="card px-6 pt-5.5 pb-6" aria-label="Your policy">
      <div class="flex items-start justify-between gap-3">
        <div>
          <h3 class="text-[21px] leading-tight font-extrabold tracking-tight">Home insurance</h3>
          <p class="text-soft">Signed {{ longDate(me.policy.signed) }}, version {{ me.policy.version }}</p>
        </div>
        <AppBadge tone="yes">Active</AppBadge>
      </div>
      <div class="my-5 text-sm">
        <p class="flex flex-wrap justify-between gap-x-3">
          <span class="font-bold">Renews on {{ longDate(me.policy.renews) }}</span>
          <span class="text-soft">{{ me.policy.days_left }} days left</span>
        </p>
        <div aria-hidden="true" class="my-2 h-1.5 overflow-hidden rounded-full bg-line">
          <div class="h-full rounded-full bg-brand" :style="{ width: `${me.policy.year_done_percent}%` }" />
        </div>
        <p class="text-soft">To cancel, write to us by {{ longDate(me.policy.cancel_by) }}.</p>
      </div>
      <dl class="grid grid-cols-3 gap-3">
        <div v-for="[value, label] in [[me.policy.pays_first, 'You pay first on each claim'], [`${me.policy.days_to_report} days`, 'To tell us about damage'], [`${me.policy.days_to_cancel} days`, 'Notice before you cancel']]" :key="label" class="flex flex-col-reverse justify-end">
          <dt class="text-[13px] leading-snug text-soft">{{ label }}</dt>
          <dd class="text-[21px] font-extrabold tracking-tight">{{ value }}</dd>
        </div>
      </dl>
    </section>
    <h3 class="heading mt-8 mb-2">What your contract says</h3>
  </template>
  <template v-else-if="paper">
    <h3 class="heading">{{ paper.name }}</h3>
    <p class="mb-3 text-soft">{{ paper.about }}</p>
  </template>

  <template v-if="paper">
    <div role="group" aria-label="Topics" class="flex flex-wrap gap-2">
      <button v-for="{ title: name } in paper.sections" :key="name" type="button" :aria-pressed="name === topic" class="flex min-h-11 items-center gap-2 rounded-xl border px-3 text-sm" :class="name === topic ? 'border-ink bg-ink font-bold text-white' : 'border-line font-medium hover:border-edge'" @click="topic = name">
        <AppIcon v-if="chosen === 'insurance'" :name="name" :size="19" />{{ name }}
      </button>
    </div>
  </template>

  <div v-if="section" class="mt-4 rounded-2xl bg-calm px-5 py-4">
    <h4 class="text-sm font-bold text-soft">Summary, written by AI. The rules below are what counts</h4>
    <p class="mt-1">{{ section.summary }}</p>
  </div>
  <div class="mt-4 flex flex-col gap-3">
    <article v-for="rule in rules" :id="`rule-${rule.ref}`" :key="rule.ref" class="card px-5 py-4.5" :class="{ 'outline-2 outline-brand': rule.ref === lit }">
      <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5">
        <h4 class="font-bold">{{ rule.title }}</h4>
        <AppBadge v-if="rule.tag && rule.tag_kind" :tone="rule.tag_kind">{{ rule.tag }}</AppBadge>
        <AppBadge v-else-if="rule.applies" tone="yes">Applies to you</AppBadge>
        <AppBadge v-else-if="rule.applies === false" tone="info">Not for you</AppBadge>
      </div>
      <p v-for="part in opened.has(rule.ref) ? paragraphs(rule.text) : paragraphs(rule.text).slice(0, 1)" :key="part" class="mt-1.5 text-[#3a4644]">{{ part }}</p>
      <div class="flex min-h-11 items-end justify-between gap-3">
        <p class="text-[13px] text-soft first-letter:uppercase">{{ word }} {{ rule.number }}</p>
        <button v-if="paragraphs(rule.text).length > 1" type="button" class="min-h-11 text-sm font-semibold text-brand hover:underline" :aria-expanded="opened.has(rule.ref)" :aria-label="`${opened.has(rule.ref) ? 'Show less' : 'Read all'}: ${rule.title}`" @click="opened.has(rule.ref) ? opened.delete(rule.ref) : opened.add(rule.ref)">{{ opened.has(rule.ref) ? "Show less" : "Read all" }}</button>
      </div>
    </article>
  </div>
  <InvoiceChart v-if="chosen === 'insurance' && invoices.length" class="mt-8" :invoices="invoices" @ask="(question) => emit('ask', question)" />
</template>
