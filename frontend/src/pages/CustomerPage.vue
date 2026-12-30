<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import { api, chooseClient, demoClient, useCall, type ClientName, type DocumentOut, type Invoice, type Me, type Message, type Source } from "../lib/api";
import AnswerCard from "../parts/AnswerCard.vue";
import AppIcon from "../parts/AppIcon.vue";
import DocumentsPanel from "../parts/DocumentsPanel.vue";

const IDEAS = [
  ["Get my money back", "Water damaged my kitchen. When do I get my money back?"],
  ["Stolen bike", "My bike was stolen from the courtyard. Am I covered?"],
  ["Damp on the wall", "I found damp behind a wardrobe. Is it covered?"],
  ["Price went up", "Why did my price go up?"],
  ["Away for two months", "I’ll be away for two months. Am I covered?"],
  ["Boxes in the cellar", "Water from the washing machine ruined boxes on the floor of my locked cellar. Do you pay?"],
  ["Locked out", "I lost my keys and I am locked out. Who opens the door, and do you pay for a new lock?"],
  ["Renting a room", "Can I rent a room to tourists?"],
] as const;

const me = ref<Me>();
const documents = ref<DocumentOut[]>([]);
const invoices = ref<Invoice[]>([]);
const messages = ref<Message[]>([]);
const people = ref<ClientName[]>([]);
const usesSamples = ref(false);
const draft = ref("");
// The question on its way to the server.
const waiting = ref("");
// Most answers take 4 to 6 seconds. After that, the AI is probably reading everything.
const takesLong = ref(false);
const showsDocuments = ref(false);
const chat = ref<HTMLElement>();
const panel = ref<InstanceType<typeof DocumentsPanel>>();
const { error, run } = useCall();

const canSend = computed(() => draft.value.trim() !== "" && !waiting.value);

onMounted(async () => {
  await load();
  usesSamples.value = (await run(api.health))?.ai === "sample";
});

async function load() {
  await run(async () => {
    [me.value, documents.value, invoices.value, messages.value, people.value] = await Promise.all([
      api.me(), api.documents(), api.invoices(), api.messages(), api.demoClients(),
    ]);
  });
  await scrollToLast();
}

async function changePerson(event: Event) {
  chooseClient((event.target as HTMLSelectElement).value);
  waiting.value = "";
  await load();
}

async function ask(text: string) {
  const question = text.trim();
  if (!question || waiting.value) return;
  const asker = demoClient.value;
  waiting.value = question;
  draft.value = "";
  showsDocuments.value = false;
  await scrollToLast();
  takesLong.value = false;
  const timer = setTimeout(() => (takesLong.value = true), 7000);
  const message = await run(() => api.ask(question));
  clearTimeout(timer);
  // Somebody else may be chosen by now.
  if (asker !== demoClient.value) return;
  waiting.value = "";
  if (!message) {
    draft.value = question;
    return;
  }
  messages.value.push(message);
  await scrollToLast();
  const rule = message.answer.sources?.[0];
  if (rule) panel.value?.show(rule.ref);
}

async function rate(message: Message, rating: "helps" | "asked") {
  const changed = await run(() => api.rate(message.id, rating));
  if (changed) message.rating = changed.rating;
}

function openRule(source: Source) {
  showsDocuments.value = true;
  nextTick(() => panel.value?.show(source.ref));
}

function sendOnEnter(event: KeyboardEvent) {
  if (event.shiftKey || event.isComposing) return;
  event.preventDefault();
  ask(draft.value);
}

/** Shows the start of the last message, because an answer can be longer than the screen. */
async function scrollToLast() {
  await nextTick();
  chat.value?.querySelector("[role=log] > :last-child")?.scrollIntoView({ block: "start" });
}
</script>

<template>
  <div class="relative flex min-h-0 flex-1">
    <main class="flex min-w-0 flex-1 flex-col">
      <div ref="chat" class="min-h-0 flex-1 overflow-y-auto">
        <div class="mx-auto flex max-w-160 flex-col gap-5 px-6 pt-7 pb-4">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <h1 class="title">Hi {{ me?.client.first_name }}, what happened?</h1>
            <label class="relative">
              <span class="sr-only">Try the demo as</span>
              <select :value="demoClient" class="min-h-11 appearance-none rounded-xl border border-edge bg-white pr-10 pl-4 text-sm font-bold" @change="changePerson">
                <option v-for="person in people" :key="person.id" :value="person.id">As {{ person.name }}</option>
              </select>
              <AppIcon name="down" :size="18" class="pointer-events-none absolute top-3.5 right-3.5" />
            </label>
            <button type="button" class="button two:hidden" @click="showsDocuments = true">Documents</button>
          </div>
          <p v-if="!messages.length && !waiting" class="text-soft">
            Ask about your home insurance. Every answer shows the rule it comes from, and you can always ask for a person.
          </p>
          <div role="log" aria-label="Conversation" class="flex flex-col gap-5">
            <div v-for="message in messages" :key="message.id" class="flex scroll-mt-4 flex-col gap-5">
              <p v-if="message.question" class="max-w-[85%] self-end rounded-[22px] rounded-br-md bg-ink px-4.5 py-3 wrap-anywhere whitespace-pre-line text-white">{{ message.question }}</p>
              <div class="card rounded-[22px] rounded-bl-md p-5">
                <AnswerCard :answer="message.answer" @open="openRule" />
                <div v-if="message.question && message.answer.kind !== 'help'" class="mt-4">
                  <p v-if="message.rating === 'asked'" role="status" class="font-semibold text-brand">A person will read your question. The answer will arrive here.</p>
                  <p v-else-if="message.rating === 'helps'" role="status" class="font-semibold text-brand">Thank you. Good to know.</p>
                  <div v-else class="flex flex-wrap gap-2">
                    <button v-if="message.answer.kind !== 'failed'" type="button" class="button border-edge" @click="rate(message, 'helps')">That helps</button>
                    <button type="button" class="button border-edge" @click="rate(message, 'asked')">Ask a person</button>
                  </div>
                </div>
              </div>
            </div>
            <div v-if="waiting" class="flex scroll-mt-4 flex-col gap-5">
              <p class="max-w-[85%] self-end rounded-[22px] rounded-br-md bg-ink px-4.5 py-3 wrap-anywhere whitespace-pre-line text-white">{{ waiting }}</p>
              <p role="status" class="card self-start rounded-[22px] rounded-bl-md px-5 py-4 text-soft">
                {{ takesLong ? "Still reading. Hard questions take longer" : "Reading your documents" }}<span aria-hidden="true" class="dots"><span>.</span><span>.</span><span>.</span></span>
              </p>
            </div>
          </div>
          <p v-if="error" role="alert" class="rounded-2xl bg-no px-4 py-3 font-semibold text-no-ink">{{ error }}</p>
        </div>
      </div>

      <div class="mx-auto w-full max-w-160 px-6 pb-4">
        <div class="-mx-6 flex gap-2 overflow-x-auto px-6 py-2.5 [scrollbar-width:none]">
          <button v-for="[name, question] in IDEAS" :key="name" type="button" :disabled="!!waiting" class="min-h-11 flex-none rounded-full border border-line px-4 text-sm font-semibold hover:border-edge disabled:text-edge" @click="ask(question)">{{ name }}</button>
        </div>
        <form class="flex items-end gap-2 rounded-[32px] border border-line py-2 pr-2 pl-5.5 shadow-card focus-within:outline-2 focus-within:outline-ink" @submit.prevent="ask(draft)">
          <label for="question" class="sr-only">Your question</label>
          <textarea id="question" v-model="draft" rows="1" maxlength="500" placeholder="Ask a question" class="field-sizing-content max-h-32 min-h-12 flex-1 resize-none py-3 outline-none" @keydown.enter="sendOnEnter" />
          <button type="submit" aria-label="Send question" :disabled="!canSend" class="grid size-12 flex-none place-items-center rounded-full bg-ink text-white disabled:bg-edge"><AppIcon name="send" /></button>
        </form>
        <p class="mt-3 text-center text-[13px] text-soft">Our claims team decides each claim. Demo with made-up data{{ usesSamples ? " and sample answers, not a real AI" : "" }}.</p>
      </div>
    </main>

    <aside aria-label="Your documents" class="w-[46%] max-w-150 flex-none overflow-y-auto border-l border-line bg-white px-6 pt-6 pb-10 max-two:absolute max-two:inset-0 max-two:z-10 max-two:w-full max-two:max-w-none max-two:border-0" :class="{ 'max-two:hidden': !showsDocuments }">
      <button type="button" class="button mb-4 two:hidden" @click="showsDocuments = false">Back to chat</button>
      <DocumentsPanel v-if="me" ref="panel" :key="me.client.id" :me="me" :documents="documents" :invoices="invoices" @ask="ask" />
    </aside>
  </div>
</template>
