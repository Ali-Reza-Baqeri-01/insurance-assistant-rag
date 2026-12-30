<script setup lang="ts">
import { onMounted } from "vue";
import { api } from "./lib/api";
import { openProblems } from "./lib/open-problems";
import AppIcon from "./parts/AppIcon.vue";

onMounted(async () => {
  // Only the small number next to "Admin". If it fails, the page still works.
  const problems = await api.problems().catch(() => []);
  openProblems.value ??= problems.filter((problem) => problem.is_open).length;
});
</script>

<template>
  <div class="flex h-dvh flex-col">
    <header class="flex flex-none items-center gap-3 border-b border-line px-6 py-3 max-two:px-4 max-[480px]:gap-1 max-[480px]:px-3">
      <RouterLink to="/" class="flex items-center gap-2 text-lg font-extrabold tracking-tight text-brand"><AppIcon name="home" :size="28" /><span class="max-[420px]:sr-only">Tettomio</span></RouterLink>
      <RouterLink to="/about" class="ml-auto flex min-h-11 items-center px-2 text-sm font-bold hover:underline" active-class="underline">About</RouterLink>
      <nav aria-label="Choose a side" class="flex rounded-full border border-line p-1 shadow-card">
        <RouterLink to="/" class="flex min-h-11 items-center rounded-full px-3.5 text-sm font-bold" :class="$route.name === 'customer' ? 'bg-ink text-white' : ''">Customer</RouterLink>
        <RouterLink to="/admin/clients" class="flex min-h-11 items-center rounded-full px-3.5 text-sm font-bold whitespace-nowrap" :class="$route.path.startsWith('/admin') ? 'bg-ink text-white' : ''">Admin<template v-if="openProblems">&nbsp;({{ openProblems }})</template></RouterLink>
      </nav>
    </header>
    <RouterView />
  </div>
</template>
