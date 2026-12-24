<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: number
  }>(),
  {
    size: 28,
  },
)
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 32 32"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-hidden="true"
    class="shrink-0"
  >
    <rect width="32" height="32" rx="7.5" fill="#18181B" />
    <circle cx="9.2" cy="9.8" r="2.5" fill="#FFFFFF" />
    <path
      d="M11.7 9.8H20.2C22.1 9.8 23.6 11.3 23.6 13.2C23.6 15.1 22.1 16.6 20.2 16.6H12.2C10.3 16.6 8.8 18.1 8.8 20C8.8 21.9 10.3 23.4 12.2 23.4H14.8"
      stroke="#FFFFFF"
      stroke-width="2.2"
      stroke-linecap="round"
    />
    <path
      d="M17.4 18.2L25.4 22.1L21.3 23.2L19.8 27.1L17.4 18.2Z"
      fill="#60A5FA"
      stroke="#FFFFFF"
      stroke-width="1.15"
      stroke-linejoin="round"
    />
  </svg>
</template>
