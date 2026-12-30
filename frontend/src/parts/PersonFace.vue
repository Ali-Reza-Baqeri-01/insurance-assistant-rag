<script setup lang="ts">
import { initials } from "../lib/format";

defineProps<{ name: string; colour: string }>();
</script>

<template>
  <span aria-hidden="true" class="grid size-11 flex-none place-items-center rounded-full text-sm font-extrabold" :style="{ background: colour }">
    {{ initials(name) }}
  </span>
</template>
