<script setup>
import { ref } from 'vue'
import { BotIcon, XIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import AgentWorkspace from '@/components/AgentWorkspace.vue'

const open = ref(false)
</script>

<template>
  <div class="fixed bottom-4 right-4 z-40 flex flex-col items-end gap-2">
    <AgentWorkspace v-if="open" variant="widget" @close="open = false" />
    <Button
      type="button"
      size="lg"
      class="h-12 gap-2 rounded-full border-amber-600/40 bg-amber-600 px-5 text-white shadow-lg hover:bg-amber-700 dark:border-amber-400/40 dark:bg-amber-500 dark:text-black dark:hover:bg-amber-400"
      @click="open = !open"
    >
      <XIcon v-if="open" class="size-4" />
      <BotIcon v-else class="size-4" />
      {{ open ? 'Cerrar' : 'Agente' }}
    </Button>
  </div>
</template>
