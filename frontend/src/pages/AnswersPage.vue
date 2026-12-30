<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api, useCall, type Problem } from "../lib/api";
import { customers, excerpt } from "../lib/format";
import { openProblems } from "../lib/open-problems";
import type { Tone } from "../lib/tones";
import AppBadge from "../parts/AppBadge.vue";
import MarkedText from "../parts/MarkedText.vue";

const props = defineProps<{ id?: string }>();
const router = useRouter();

const WHY: Record<Problem["why"], { tone: Tone; name: string; text: string }> = {
  unclear: { tone: "limit", name: "Unclear in the contract", text: "The contract itself is not clear, so the AI could not be either." },
  wrong: { tone: "no", name: "AI got it wrong", text: "The AI missed an important condition in the clause." },
  missing: { tone: "info", name: "Not in the contract", text: "The contract says nothing about this, so the AI did not guess." },
  asked: { tone: "info", name: "Asked for a person", text: "The customer wanted a clearer answer." },
  failed: { tone: "no", name: "No answer", text: "The AI made no answer that passed our checks, or it was not available." },
};

const problems = ref<Problem[]>([]);
const text = ref("");
const note = ref("");
const suggested = ref("");
const { error, busy, run } = useCall();

const chosen = computed(() => problems.value.find((problem) => String(problem.id) === props.id) ?? problems.value[0]);
const open = computed(() => problems.value.filter((problem) => problem.is_open));
const waiting = computed(() => open.value.reduce((sum, problem) => sum + problem.customers, 0));
const waitingHere = computed(() => chosen.value?.askers.filter((asker) => asker.is_waiting) ?? []);
const canSave = computed(() => {
  const written = text.value.trim();
  return !busy.value && written.length >= 10 && (chosen.value?.is_open || written !== chosen.value?.approved_text);
});

onMounted(load);
watch(() => chosen.value?.id, () => {
  text.value = chosen.value?.approved_text ?? "";
  note.value = suggested.value = "";
});
watch(open, (list) => (openProblems.value = list.length));

async function load() {
  problems.value = (await run(api.problems)) ?? problems.value;
}

async function suggest() {
  const problem = chosen.value!;
  const suggestion = await run(() => api.suggest(problem.id));
  if (!suggestion || chosen.value?.id !== problem.id) return;
  text.value = suggested.value = suggestion.text;
  note.value = "This is a draft by AI. Read it and change it before you save.";
}

async function save() {
  const problem = chosen.value!;
  const names = waitingHere.value.map((asker) => asker.client.first_name);
  const saved = await run(() => api.approve(problem.id, text.value));
  if (!saved) return;
  replace(saved);
  const who = names.length ? `${[...new Set(names)].join(" and ")} received it in the chat. ` : "";
  note.value = `Saved. ${who}Customers who ask the same will get your words from now on.`;
}

async function markForNextVersion() {
  const problem = chosen.value!;
  const saved = await run(() => api.nextVersion(problem.id, !problem.fix_in_next_version));
  if (saved) replace(saved);
}

async function split(messageId: number) {
  const own = await run(() => api.split(chosen.value!.id, messageId));
  if (!own) return;
  await load();
  router.push({ name: "answers", params: { id: own.id } });
}

function replace(saved: Problem) {
  problems.value = problems.value.map((problem) => (problem.id === saved.id ? saved : problem));
}
</script>

<template>
  <div class="flex min-h-0 flex-1">
    <section aria-label="Answers to fix" class="w-105 flex-none overflow-y-auto px-5 py-5 max-two:w-full" :class="{ 'max-two:hidden': id }">
      <h1 class="title">{{ open.length === 1 ? "1 answer" : `${open.length} answers` }} to fix</h1>
      <p class="mb-5 text-soft">{{ customers(waiting) }} waiting for clearer answers</p>
      <ul class="flex flex-col gap-3">
        <li v-for="problem in problems" :key="problem.id">
          <RouterLink :to="{ name: 'answers', params: { id: problem.id } }" class="card block p-5" :class="{ 'outline-2 outline-ink': problem.id === chosen?.id }" :aria-current="problem.id === chosen?.id">
            <AppBadge v-if="problem.is_open" :tone="WHY[problem.why].tone">{{ WHY[problem.why].name }}</AppBadge>
            <AppBadge v-else tone="yes">Fixed</AppBadge>
            <span class="mt-2.5 block font-bold wrap-anywhere">{{ problem.question }}</span>
            <span class="text-[15px] text-soft">{{ customers(problem.customers) }}, contract version {{ problem.contract_version }}</span>
          </RouterLink>
        </li>
      </ul>
    </section>
    <section aria-label="Question" class="min-w-0 flex-1 overflow-y-auto px-5 py-5" :class="{ 'max-two:hidden': !id }">
      <RouterLink :to="{ name: 'answers' }" class="button mb-4 two:hidden">All questions</RouterLink>
      <div v-if="chosen" class="card max-w-180 p-7 max-two:p-5">
        <h2 class="text-[22px] leading-tight font-extrabold tracking-tight wrap-anywhere">{{ chosen.question }}</h2>
        <p class="mt-1 text-soft">{{ WHY[chosen.why].text }}</p>

        <div v-if="chosen.askers.length" class="mt-5 rounded-2xl bg-info px-4.5 py-3.5">
          <h3 class="text-sm font-bold text-info-ink">Asked in the chat</h3>
          <div v-for="asker in chosen.askers" :key="asker.message_id" class="flex flex-wrap items-center justify-between gap-x-4">
            <p class="wrap-anywhere"><span class="font-bold">{{ asker.client.first_name }}:</span> {{ asker.question }}</p>
            <button v-if="asker.is_waiting && chosen.customers > 1" type="button" class="min-h-11 text-sm font-bold text-info-ink underline" :disabled="busy" @click="split(asker.message_id)">Different question</button>
          </div>
        </div>

        <div class="mt-5 grid gap-3.5 min-[620px]:grid-cols-2">
          <div class="rounded-2xl bg-page px-4.5 py-4">
            <h3 class="mb-1.5 text-sm font-bold text-soft">The AI said</h3>
            <p>{{ chosen.ai_title }}. {{ chosen.ai_text }}</p>
          </div>
          <div class="rounded-2xl bg-yes/60 px-4.5 py-4">
            <h3 class="mb-1.5 text-sm font-bold text-[#084f4f]">The contract says</h3>
            <p v-for="source in chosen.sources" :key="source.ref" class="mb-2 last:mb-0"><MarkedText :text="excerpt(source.text, source.marks)" :marks="source.marks" /> <span class="text-[13px] text-soft">{{ source.label }}</span></p>
            <p v-if="!chosen.sources.length">Nothing about this.</p>
          </div>
        </div>

        <label for="answer" class="mt-6 mb-2 block font-bold">What should customers hear?</label>
        <textarea id="answer" v-model="text" rows="5" maxlength="600" placeholder="Write the correct answer" class="w-full rounded-2xl border border-edge px-4.5 py-3.5" />
        <div class="mt-3 flex flex-wrap gap-2.5">
          <button type="button" class="button button-dark" :disabled="!canSave" @click="save">Save answer</button>
          <button type="button" class="button" :disabled="busy" @click="suggest">Suggest with AI</button>
          <button type="button" class="button" :disabled="busy" :aria-pressed="chosen.fix_in_next_version" @click="markForNextVersion">{{ chosen.fix_in_next_version ? "On the list for the next contract" : "Fix in the next contract" }}</button>
        </div>
        <p role="status" class="mt-3 font-semibold text-brand empty:hidden">{{ busy ? "One moment…" : note }}</p>
        <p v-if="error" role="alert" class="mt-3 rounded-2xl bg-no px-4 py-3 font-semibold text-no-ink">{{ error }}</p>
      </div>
    </section>
  </div>
</template>
