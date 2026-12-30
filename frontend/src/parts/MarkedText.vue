<script setup lang="ts">
import { pieces } from "../lib/format";

defineProps<{ text: string; marks?: string[] }>();
</script>

<template>
  <template v-for="(piece, index) in pieces(text, marks)" :key="index">
    <mark v-if="piece.marked" class="rounded bg-mark text-ink">{{ piece.text }}</mark>
    <template v-else>{{ piece.text }}</template>
  </template>
</template>
