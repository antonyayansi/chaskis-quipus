<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import {
  ArrowLeftIcon,
  BookOpenIcon,
  BotIcon,
  CircleAlertIcon,
  DatabaseIcon,
  FingerprintIcon,
  ListOrderedIcon,
  LoaderCircleIcon,
  Maximize2Icon,
  Minimize2Icon,
  MoonIcon,
  PlayIcon,
  SendIcon,
  ShieldIcon,
  SparklesIcon,
  SquareTerminalIcon,
  SunIcon,
  TableIcon,
  Trash2Icon,
  TrophyIcon,
  UserIcon,
  XIcon,
} from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Bubble, BubbleContent } from '@/components/ui/bubble'
import { Button } from '@/components/ui/button'
import { CodeBlock, CodeBlockContent } from '@/components/ui/code-block'
import { Message, MessageContent } from '@/components/ui/message'
import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceIcon,
  TraceLine,
  TraceTitle,
} from '@/components/ui/trace'
import MarkdownReply from '@/components/MarkdownReply.vue'
import PerspectiveTable from '@/components/PerspectiveTable.vue'
import { useAgentChat } from '@/composables/useAgentChat'
import { useTheme } from '@/lib/useTheme'

const props = defineProps({
  variant: { type: String, default: 'widget' },
})

const emit = defineEmits(['close'])

const { isDark, toggle: toggleTheme } = useTheme()
const {
  input,
  loading,
  openState,
  sqlLab,
  localSql,
  localBusy,
  localTables,
  localResult,
  scroller,
  messages,
  suggestions,
  getText,
  getSteps,
  getTables,
  isStreaming,
  getSummary,
  stepStatus,
  stepTitle,
  send,
  runBrowserSql,
  toggleSqlLab,
  outputPreview,
  clearChat,
} = useAgentChat()

const isPage = computed(() => props.variant === 'page')

const suggestionIcons = {
  trophy: TrophyIcon,
  finger: FingerprintIcon,
  sql: SquareTerminalIcon,
  shield: ShieldIcon,
  book: BookOpenIcon,
}

const toolMeta = {
  get_ranking_summary: ListOrderedIcon,
  get_candidate: FingerprintIcon,
  get_model_notes: BookOpenIcon,
  get_controls: ShieldIcon,
  list_sql_sources: DatabaseIcon,
  run_sql: SquareTerminalIcon,
}

function toolIcon(name) {
  return toolMeta[name] || SparklesIcon
}
</script>

<template>
  <div
    class="flex flex-col bg-background text-foreground"
    :class="isPage ? 'h-svh' : 'h-[min(80vh,640px)] w-[min(100vw-2rem,460px)] overflow-hidden rounded-xl border shadow-lg'"
  >
    <header class="flex shrink-0 items-center justify-between gap-2 border-b bg-background px-3 py-2.5">
      <div class="flex min-w-0 items-center gap-2.5">
        <RouterLink
          v-if="isPage"
          to="/"
          class="inline-flex size-8 items-center justify-center rounded-lg border hover:bg-muted"
          title="Volver"
        >
          <ArrowLeftIcon class="size-4" />
        </RouterLink>
        <div class="flex size-9 shrink-0 items-center justify-center rounded-lg border bg-background">
          <BotIcon class="size-4" />
        </div>
        <div class="min-w-0">
          <div class="flex items-center gap-1.5 text-sm font-semibold">
            Agente de evidencia
          </div>
          <div class="truncate text-[11px] text-muted-foreground">
            Firma Huánuco · solo evidencia sellada
          </div>
        </div>
      </div>
      <div class="flex items-center gap-0.5">
        <Button
          size="icon-sm"
          variant="ghost"
          :title="isDark ? 'Claro' : 'Oscuro'"
          @click="toggleTheme"
        >
          <MoonIcon v-if="!isDark" class="size-4" />
          <SunIcon v-else class="size-4" />
        </Button>
        <Button
          size="icon-sm"
          variant="ghost"
          title="Borrar chat"
          :disabled="loading"
          @click="clearChat"
        >
          <Trash2Icon class="size-4" />
        </Button>
        <Button
          size="icon-sm"
          variant="ghost"
          :class="sqlLab ? 'bg-muted' : ''"
          title="Consultas"
          @click="toggleSqlLab"
        >
          <DatabaseIcon class="size-4" />
        </Button>
        <RouterLink
          v-if="!isPage"
          to="/agente"
          class="inline-flex size-7 items-center justify-center rounded-md hover:bg-muted"
          title="Pantalla completa"
        >
          <Maximize2Icon class="size-4" />
        </RouterLink>
        <RouterLink
          v-else
          to="/"
          class="inline-flex size-7 items-center justify-center rounded-md hover:bg-muted"
          title="Minimizar"
        >
          <Minimize2Icon class="size-4" />
        </RouterLink>
        <Button
          v-if="!isPage"
          size="icon-sm"
          variant="ghost"
          title="Cerrar"
          @click="emit('close')"
        >
          <XIcon class="size-4" />
        </Button>
      </div>
    </header>

    <div v-if="sqlLab" class="shrink-0 space-y-2 border-b bg-background p-3">
      <div class="flex items-center justify-between gap-2 text-xs">
        <span class="inline-flex items-center gap-1.5 font-medium">
          <DatabaseIcon class="size-3.5" />
          Consulta
        </span>
        <span class="truncate text-muted-foreground">{{ localTables.join(', ') || '…' }}</span>
      </div>
      <textarea
        v-model="localSql"
        rows="3"
        class="w-full rounded-lg border bg-background px-2.5 py-2 font-mono text-[11px] outline-none focus-visible:ring-2 focus-visible:ring-ring"
        spellcheck="false"
      />
      <Button size="sm" class="h-8 gap-1.5" :disabled="localBusy" @click="runBrowserSql">
        <LoaderCircleIcon v-if="localBusy" class="size-3.5 animate-spin" />
        <PlayIcon v-else class="size-3.5" />
        Correr
      </Button>
      <p v-if="localResult?.error" class="flex items-start gap-1.5 text-xs text-destructive">
        <CircleAlertIcon class="mt-0.5 size-3.5 shrink-0" />
        {{ localResult.error }}
      </p>
      <PerspectiveTable
        v-if="localResult?.rows?.length"
        title="Resultado local"
        :sql="localResult.sql"
        :columns="localResult.columns"
        :rows="localResult.rows"
      />
    </div>

    <div
      ref="scroller"
      class="min-h-0 flex-1 space-y-4 overflow-y-auto bg-background px-3 py-4"
      :class="isPage ? 'mx-auto w-full max-w-3xl' : ''"
    >
      <template v-for="message in messages" :key="message.id">
        <Message v-if="message.role === 'user'" align="end">
          <div class="flex size-7 shrink-0 items-center justify-center rounded-full border bg-background">
            <UserIcon class="size-3.5" />
          </div>
          <MessageContent>
            <Bubble align="end" variant="outline">
              <BubbleContent>{{ getText(message) }}</BubbleContent>
            </Bubble>
          </MessageContent>
        </Message>

        <Message v-else>
          <div class="flex size-7 shrink-0 items-center justify-center rounded-full border bg-background">
            <BotIcon class="size-3.5" />
          </div>
          <MessageContent class="gap-3">
            <Trace v-if="getSteps(message).length">
              <TraceCollapsible
                :open="openState[message.id] ?? getSummary(message).running"
                :unmount-on-hide="false"
                @update:open="openState[message.id] = $event"
              >
                <TraceCollapsibleTrigger>
                  <TraceLine :status="getSummary(message).status">
                    <TraceIcon>
                      <LoaderCircleIcon
                        v-if="getSummary(message).status === 'running'"
                        class="animate-spin"
                      />
                      <CircleAlertIcon
                        v-else-if="getSummary(message).status === 'error'"
                      />
                      <SparklesIcon v-else />
                    </TraceIcon>
                    <TraceTitle>{{ getSummary(message).title }}</TraceTitle>
                  </TraceLine>
                </TraceCollapsibleTrigger>
                <TraceCollapsibleContent>
                  <Trace>
                    <template v-for="part in getSteps(message)" :key="part.toolCallId">
                      <TraceLine
                        v-if="part.state === 'input-available'"
                        :status="stepStatus(part, isStreaming(message))"
                      >
                        <TraceIcon>
                          <LoaderCircleIcon class="animate-spin" />
                        </TraceIcon>
                        <TraceTitle>{{ stepTitle(part, isStreaming(message)) }}</TraceTitle>
                      </TraceLine>

                      <TraceCollapsible v-else :default-open="part.name === 'run_sql'">
                        <TraceCollapsibleTrigger>
                          <TraceLine :status="stepStatus(part, isStreaming(message))">
                            <TraceIcon>
                              <CircleAlertIcon
                                v-if="part.state === 'output-error'"
                                class="text-destructive"
                              />
                              <component :is="toolIcon(part.name)" v-else />
                            </TraceIcon>
                            <TraceTitle>{{ stepTitle(part, isStreaming(message)) }}</TraceTitle>
                          </TraceLine>
                        </TraceCollapsibleTrigger>
                        <TraceCollapsibleContent>
                          <CodeBlock
                            v-if="part.state === 'output-error'"
                            size="sm"
                            variant="destructive"
                          >
                            <CodeBlockContent wrap class="max-h-40 text-[10px]">
                              {{ part.errorText }}
                            </CodeBlockContent>
                          </CodeBlock>
                          <div v-else class="space-y-2">
                            <Badge variant="secondary" class="gap-1 text-[10px]">
                              <component :is="toolIcon(part.name)" class="size-3" />
                              {{ part.title || part.name }}
                            </Badge>
                            <CodeBlock size="sm">
                              <CodeBlockContent wrap class="max-h-40 text-[10px]">
                                {{ outputPreview(part) }}
                              </CodeBlockContent>
                            </CodeBlock>
                          </div>
                        </TraceCollapsibleContent>
                      </TraceCollapsible>
                    </template>
                  </Trace>
                </TraceCollapsibleContent>
              </TraceCollapsible>
            </Trace>

            <div v-for="t in getTables(message)" :key="t.id" class="space-y-1">
              <div class="flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
                <TableIcon class="size-3.5" />
                {{ t.title }}
              </div>
              <PerspectiveTable
                :title="t.title"
                :sql="t.sql || ''"
                :columns="t.columns"
                :rows="t.rows"
              />
            </div>

            <div v-if="getText(message)" class="rounded-lg border bg-background px-3 py-2">
              <MarkdownReply :content="getText(message)" />
            </div>
          </MessageContent>
        </Message>
      </template>
    </div>

    <footer
      class="shrink-0 space-y-2 border-t bg-background p-3"
      :class="isPage ? 'mx-auto w-full max-w-3xl' : ''"
    >
      <div class="flex flex-wrap gap-1.5">
        <Button
          v-for="s in suggestions"
          :key="s.label"
          size="sm"
          variant="outline"
          class="h-8 gap-1.5 rounded-full px-3 text-xs"
          :disabled="loading"
          @click="send(s.prompt)"
        >
          <component :is="suggestionIcons[s.key]" class="size-3.5 opacity-80" />
          {{ s.label }}
        </Button>
      </div>
      <form class="flex gap-2" @submit.prevent="send()">
        <input
          v-model="input"
          class="flex h-10 w-full rounded-xl border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
          placeholder="Pregunta sobre el ranking, un quipu o el modelo…"
          :disabled="loading"
        />
        <Button type="submit" size="icon" class="size-10 rounded-xl" :disabled="loading">
          <LoaderCircleIcon v-if="loading" class="size-4 animate-spin" />
          <SendIcon v-else class="size-4" />
        </Button>
      </form>
    </footer>
  </div>
</template>
