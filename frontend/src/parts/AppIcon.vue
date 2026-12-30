<script setup lang="ts">
const PATHS = {
  // Answers
  yes: "M5 12.5l4.5 4.5L19 7.5",
  no: "M7 7l10 10M17 7L7 17",
  depends: "M12 6.5v7M12 17.5v.01",
  info: "M12 11v6M12 7v.01",
  // Documents
  insurance: "M12 3.5l7 3v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9v-5zM9 12l2.2 2.2L15.2 10",
  area: "M12 21s6.5-6 6.5-11a6.5 6.5 0 0 0-13 0c0 5 6.5 11 6.5 11zM12 12.2a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4z",
  identity:
    "M4 6h16v12H4zM8.5 12.5a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6zM5.8 15.5c.6-1.3 1.5-1.9 2.7-1.9s2.1.6 2.7 1.9M14 10h3.5M14 13.500h3.5",
  security: "M7 11h10v9H7zM9 11V8a3 3 0 0 1 6 0v3M12 14.5v2",
  payments: "M4 7h16v11H4zM4 10.5h16M7.5 14.5h3",
  claims: "M6 4h12v16H6zM9 9h6M9 12.5h6M9 16h3.5",
  help: "M12 20.5s-7.5-4.5-7.5-10A4.3 4.3 0 0 1 12 7.800a4.3 4.3 0 0 1 7.5 2.700c0 5.5-7.5 10-7.5 10z",
  // Topics of the contract
  Water: "M12 3.5s6 6.3 6 11a6 6 0 0 1-12 0c0-4.7 6-11 6-11zM9.5 15a2.5 2.5 0 0 0 2.5 2.5",
  Theft: "M6 11h12v9H6zM8.5 11V7.5a3.5 3.5 0 0 1 7 0V11M12 14.5v2",
  Costs: "M17 6.5A7 7 0 1 0 17 17.5M4 10.5h9M4 13.5h9",
  Reporting: "M5 6h14v14H5zM5 10.5h14M9 3.5V7M15 3.5V7M9.5 15l2 2 3.5-3.5",
  Away: "M6 8h12v12H6zM9 8V4.5h6V8M9.5 11.5v5M14.5 11.5v5",
  "Your home": "M4 11.5L12 4.5l8 7V20H4zM10 20v-5h4v5",
  Ending: "M7 4h7l4 4v12H7zM14 4v4h4M10 12l5 5M15 12l-5 5",
  "Fire and more": "M12 3.500c.5 3.5 5.5 5.5 5.5 10.500a5.5 5.5 0 0 1-11 0c0-2 1-3.5 2.2-4.5.3 1.3 1 2 1.8 2.300C10.2 9 10.5 6 12 3.500z",
  "Other people":
    "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3.5 19c.5-3.3 2.6-5 5.5-5s5 1.7 5.5 5M15.5 5.300a3 3 0 0 1 0 5.400M17 14.300c2 .6 3.2 2.2 3.5 4.7",
  "Words we use": "M5 5h5.500a1.5 1.5 0 0 1 1.5 1.500V19M19 5h-5.500A1.5 1.5 0 0 0 12 6.500M5 5v12.500h5.500A1.5 1.5 0 0 1 12 19M19 5v12.500h-5.500A1.5 1.5 0 0 0 12 19",
  "What we never pay for": "M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM6.5 6.500l11 11",
  // The rest
  home: "M4 11.5L12 4.500l8 7V19a1.5 1.5 0 0 1-1.5 1.500h-13A1.5 1.5 0 0 1 4 19zM9.5 20.500V15a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v5.5",
  send: "M12 19V5M6 11l6-6 6 6",
  down: "M6 9l6 6 6-6",
  back: "M15 5l-7 7 7 7",
};
export type IconName = keyof typeof PATHS;
withDefaults(defineProps<{ name: string; size?: number }>(), { size: 24 });
const path = (name: string) => PATHS[name as IconName] ?? PATHS.info;
</script>

<template>
  <svg aria-hidden="true" class="flex-none" :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <path :d="path(name)" />
  </svg>
</template>
