<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { api, chooseClient, useCall, type Health } from "../lib/api";
import { openProblems } from "../lib/open-problems";

const router = useRouter();
const health = ref<Health>();
const { error, busy, run } = useCall();

onMounted(async () => (health.value = await run(api.health)));

async function reset() {
  await run(async () => {
    await api.reset();
    openProblems.value = (await api.problems()).filter((problem) => problem.is_open).length;
    chooseClient("giulia");
    await router.push("/");
  });
}

const PARTS = [
  ["What the AI does", [
    "Understands the question, also with spelling mistakes or in Italian",
    "First reads a summary of every section and the 8 rules closest to the question. This is fast and cheap",
    "Reads all 7 documents, about 145 rules, when the first look is not enough",
    "Joins rules from different documents, and says what each one means for the question",
    "Writes drafts for the admin",
  ]],
  ["What normal code does", [
    "Chooses the rules that fit each customer, and calculates every amount",
    "Rejects an AI answer with a wrong quote, an unknown rule, or a number that is not in the rules or the question",
    "Keeps each AI answer for a week, so the same question is not paid twice",
  ]],
  ["What a person does", [
    "Changes the rules, and sees the result for each client",
    "Checks and approves the answers that were wrong or unclear",
    "Decides every claim. The assistant never accepts or refuses one",
  ]],
  ["What is not real", [
    "Tettomio, the clients, the banks and all the rules, including the legal ones",
    "The “other customers” who asked the first three questions in Answers to fix",
    "Nobody is paid, and no email is sent",
  ]],
] as const;
</script>

<template>
  <main class="flex-1 overflow-y-auto px-6 py-8">
    <div class="mx-auto max-w-170">
      <h1 class="title">About this demo</h1>
      <p class="mt-3 text-lg">
        This is a small portfolio project, not a finished product and not insurance advice. It shows how AI can answer
        questions about a contract, show the exact rule behind each answer, and say so when it does not know.
      </p>
      <section v-for="[title, lines] in PARTS" :key="title" class="mt-7">
        <h2 class="heading mb-2">{{ title }}</h2>
        <ul class="list-disc space-y-1.5 pl-5"><li v-for="line in lines" :key="line">{{ line }}</li></ul>
      </section>
      <section class="mt-7">
        <h2 class="heading mb-2">Good to know</h2>
        <ul class="list-disc space-y-1.5 pl-5">
          <li v-if="health?.ai === 'real'">The AI is real, so it can be wrong. It stops after {{ health.daily_limit }} calls in 24 hours, or {{ health.daily_full_reads }} times reading everything, but the rest of the app keeps working</li>
          <li v-else-if="health">This copy uses a few sample answers written in advance, not a real AI</li>
          <li>Answers are in English, also when you ask in Italian</li>
          <li>There is no login. All visitors share the same data, and anybody can reset it</li>
          <li>Please do not write real names, bank accounts or other private details</li>
        </ul>
      </section>
      <section class="mt-7">
        <h2 class="heading mb-2">Try it in two minutes</h2>
        <ol class="list-decimal space-y-1.5 pl-5">
          <li>As Giulia, ask when you get your money back. Then ask the same as Lena: she gets more, because her home is in another zone</li>
          <li>In Admin, Connections, lower the river zone. Only the clients who live there change</li>
          <li>As Giulia, ask about damp behind a wardrobe, then ask for a person. Answer her in Admin, Answers to fix</li>
        </ol>
      </section>
      <p v-if="error" role="alert" class="mt-6 rounded-2xl bg-no px-4 py-3 font-semibold text-no-ink">{{ error }}</p>
      <div class="mt-8 flex flex-wrap gap-2.5">
        <RouterLink to="/" class="button button-dark" @click="chooseClient('giulia')">Ask as Giulia</RouterLink>
        <button type="button" class="button" :disabled="busy" @click="reset">Reset the demo</button>
      </div>
    </div>
  </main>
</template>
