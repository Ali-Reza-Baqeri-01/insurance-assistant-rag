<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api, useCall, type ClientDetail, type ClientRow } from "../lib/api";
import AnswerCard from "../parts/AnswerCard.vue";
import AppBadge from "../parts/AppBadge.vue";
import PersonFace from "../parts/PersonFace.vue";

const props = defineProps<{ id?: string }>();
const router = useRouter();
const rows = ref<ClientRow[]>([]);
const detail = ref<ClientDetail>();
const { error, run } = useCall();

onMounted(async () => {
  rows.value = (await run(api.clients)) ?? [];
});
watch(() => props.id ?? "giulia", async (id) => (detail.value = await run(() => api.client(id))), { immediate: true });

const openStep = (step?: string) => router.push({ name: "connections", query: { step } });
</script>

<template>
  <div class="flex min-h-0 flex-1">
    <section aria-label="Clients" class="w-105 flex-none overflow-y-auto px-5 py-5 max-two:w-full" :class="{ 'max-two:hidden': id }">
      <h1 class="title">Clients</h1>
      <p class="mb-5 text-soft">Open claims for water damage</p>
      <ul class="flex flex-col gap-2.5">
        <li v-for="row in rows" :key="row.client.id">
          <RouterLink :to="{ name: 'clients', params: { id: row.client.id } }" class="card flex items-center gap-3.5 p-4" :class="{ 'outline-2 outline-ink': row.client.id === (id ?? 'giulia') }" :aria-current="row.client.id === (id ?? 'giulia')">
            <PersonFace :name="row.client.name" :colour="row.client.colour" />
            <span class="min-w-0 flex-1"><span class="block font-bold">{{ row.client.name }}</span><span class="text-[15px] text-soft">Repair bill {{ row.repair_bill }}</span></span>
            <AppBadge :tone="row.office_visit ? 'limit' : 'yes'">{{ row.office_visit ? "Visit needed" : "No visit" }}</AppBadge>
          </RouterLink>
        </li>
      </ul>
    </section>
    <section aria-label="Client" class="min-w-0 flex-1 overflow-y-auto px-5 py-5 max-two:w-full" :class="{ 'max-two:hidden': !id }">
      <RouterLink :to="{ name: 'clients' }" class="button mb-4 two:hidden">All clients</RouterLink>
      <p v-if="error" role="alert" class="mb-4 rounded-2xl bg-no px-4 py-3 font-semibold text-no-ink">{{ error }}</p>
      <div v-if="detail" class="card max-w-180 p-7 max-two:p-5">
        <h2 class="title">{{ detail.client.name }}</h2>
        <p class="text-soft">Water damage, repair bill {{ detail.repair_bill }}</p>
        <h3 class="mt-6 mb-2.5 font-bold">What we know</h3>
        <dl class="grid grid-cols-2 gap-2.5 max-[480px]:grid-cols-1">
          <div v-for="fact in detail.facts" :key="fact.label" class="rounded-2xl bg-page px-4 py-3.5">
            <dt class="text-sm text-soft">{{ fact.label }}</dt>
            <dd><span class="block font-bold">{{ fact.value }}</span><span class="text-[15px] text-[#3a4644]">{{ fact.detail }}</span></dd>
          </div>
        </dl>
        <h3 class="mt-7 font-bold">What the assistant tells {{ detail.client.first_name }}</h3>
        <p class="mb-4 text-soft">Choose a source to see its connection.</p>
        <AnswerCard v-if="detail.answer" :answer="detail.answer" @open="(_, step) => openStep(step)" />
        <p v-else class="rounded-2xl bg-no px-4 py-3 font-semibold text-no-ink">No rule fits this client, so the assistant offers a person.</p>
      </div>
    </section>
  </div>
</template>
