<script setup lang="ts">
const TABS = [
  ["clients", "Clients"],
  ["connections", "Connections"],
  ["answers", "Answers to fix"],
] as const;
</script>

<template>
  <div class="flex min-h-0 flex-1 flex-col bg-page">
    <nav aria-label="Admin" class="flex flex-none gap-1 overflow-x-auto px-5 pt-2.5">
      <RouterLink v-for="[name, label] in TABS" :key="name" :to="{ name }" class="flex min-h-11 items-center rounded-xl px-4 text-sm font-bold whitespace-nowrap" :class="$route.name === name ? 'bg-white' : 'hover:bg-white/60'" :aria-current="$route.name === name ? 'page' : undefined">{{ label }}</RouterLink>
    </nav>
    <RouterView />
  </div>
</template>
