<script setup lang="ts">
import { nextTick, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { api, useCall, type Connections } from "../lib/api";
import AppIcon from "../parts/AppIcon.vue";
import PersonFace from "../parts/PersonFace.vue";

const route = useRoute();
const data = ref<Connections>();
const { error, busy, run } = useCall();

onMounted(async () => {
  await save(api.connections);
  await nextTick();
  document.getElementById(`step-${route.query.step}`)?.scrollIntoView({ block: "center" });
});

/** Every change returns the new results of all clients. */
async function save(action: () => Promise<Connections>) {
  data.value = (await run(action)) ?? data.value;
}

function move(index: number, by: number) {
  const steps = data.value!.steps.map(({ key, is_on }) => ({ key, is_on }));
  steps.splice(index + by, 0, ...steps.splice(index, 1));
  return save(() => api.saveSteps(steps));
}

function turn(key: string) {
  const steps = data.value!.steps.map((step) => ({ key: step.key, is_on: step.key === key ? !step.is_on : step.is_on }));
  return save(() => api.saveSteps(steps));
}

const change = (id: number, percent: number) => save(() => api.changePercent(id, Math.min(100, Math.max(0, percent))));
</script>

<template>
  <div class="flex-1 overflow-y-auto">
    <div class="mx-auto flex max-w-295 gap-7 px-5 py-5 max-two:flex-col">
      <section class="min-w-0 flex-[1.3]" aria-labelledby="steps">
        <h1 id="steps" class="title">Money back after damage</h1>
        <p class="text-soft">Connect the rules once. Each customer gets the ones that fit them.</p>
        <p v-if="error" role="alert" class="mt-4 rounded-2xl bg-no px-4.5 py-3.5 font-semibold text-no-ink">{{ error }}</p>
        <ol class="mt-4 flex flex-col gap-2.5">
          <li v-for="(step, index) in data?.steps" :id="`step-${step.key}`" :key="step.key" class="card p-5" :class="{ 'outline-2 outline-brand': route.query.step === step.key }">
            <div class="flex items-start gap-3.5">
              <span class="grid size-11 flex-none place-items-center rounded-xl bg-yes text-brand"><AppIcon :name="step.document" /></span>
              <div>
                <p class="text-sm font-semibold text-soft">{{ step.document_name }}<template v-if="!step.is_on">, not connected</template></p>
                <h2 class="font-bold" :class="{ 'text-soft': !step.is_on }">{{ step.question }}</h2>
              </div>
            </div>
            <dl v-if="step.is_on" class="mt-3">
              <div v-for="rule in step.rules" :key="rule.id" class="flex min-h-13 items-center justify-between gap-4 border-t border-line py-1">
                <dt class="text-soft">{{ rule.when }}</dt>
                <dd v-if="rule.percent === null" class="text-right font-bold">{{ rule.then }}</dd>
                <dd v-else class="flex items-center gap-2 font-bold">
                  <button type="button" class="grid size-11 place-items-center rounded-full border border-edge text-xl disabled:opacity-40" :aria-label="`${rule.when}, 10% less`" :disabled="busy || rule.percent <= 0" @click="change(rule.id, rule.percent - 10)">−</button>
                  <span class="w-13 text-center tabular-nums" aria-live="polite">{{ rule.then }}</span>
                  <button type="button" class="grid size-11 place-items-center rounded-full border border-edge text-xl disabled:opacity-40" :aria-label="`${rule.when}, 10% more`" :disabled="busy || rule.percent >= 100" @click="change(rule.id, rule.percent + 10)">+</button>
                </dd>
              </div>
            </dl>
            <div class="mt-3 flex flex-wrap gap-2">
              <button type="button" class="button border-edge" :disabled="busy || index === 0" :aria-label="`Move up: ${step.question}`" @click="move(index, -1)">Move up</button>
              <button type="button" class="button border-edge" :disabled="busy || index === data!.steps.length - 1" :aria-label="`Move down: ${step.question}`" @click="move(index, 1)">Move down</button>
              <button type="button" class="button border-edge" :disabled="busy" :aria-label="`${step.is_on ? 'Disconnect' : 'Connect'}: ${step.question}`" @click="turn(step.key)">{{ step.is_on ? "Disconnect" : "Connect" }}</button>
            </div>
          </li>
        </ol>
      </section>
      <section class="flex-1 max-two:order-first" aria-labelledby="results">
        <div class="two:sticky two:top-5">
          <h2 id="results" class="heading">What each client gets</h2>
          <p class="mb-4 text-soft">This updates when you change a rule.</p>
          <div role="status" class="mb-3 flex flex-col gap-2.5 empty:hidden">
            <p v-for="warning in data?.warnings" :key="warning" class="rounded-2xl bg-no px-4.5 py-3.5 font-semibold text-no-ink">{{ warning }}</p>
          </div>
          <ul class="flex flex-col gap-2.5">
            <li v-for="row in data?.results" :key="row.client.id">
              <RouterLink :to="{ name: 'clients', params: { id: row.client.id } }" class="card flex items-center gap-3.5 px-4.5 py-3.5">
                <PersonFace :name="row.client.name" :colour="row.client.colour" />
                <span class="flex-1"><span class="block font-bold">{{ row.client.name }}</span><span class="text-[15px] text-soft">{{ row.office_visit ? "Office visit needed" : "No office visit" }}</span></span>
                <span class="text-lg font-extrabold tabular-nums">{{ row.pays_back ?? "No answer" }}</span>
              </RouterLink>
            </li>
          </ul>
        </div>
      </section>
    </div>
  </div>
</template>
