<script setup>
import { Check } from '@lucide/vue'
import UiAvatar from '../ui/UiAvatar.vue'

defineProps({
  member: { type: Object, required: true },
  label: { type: String, required: true },
  selected: Boolean,
})
defineEmits(['toggle'])
</script>

<template>
  <button
    type="button"
    role="checkbox"
    :aria-checked="selected"
    class="press flex h-11 cursor-pointer items-center gap-2 rounded-full border pr-3.5 pl-1.5 text-[15px] transition-colors"
    :class="selected ? 'border-brand bg-brand-soft text-ink' : 'border-line bg-surface text-ink-2 hover:border-ink-3'"
    @click="$emit('toggle')"
  >
    <span class="relative">
      <UiAvatar :name="member.label" :seed="member.id" size="sm" />
      <span
        v-if="selected"
        class="absolute -right-1 -bottom-1 grid size-4 place-items-center rounded-full bg-brand text-brand-ink ring-2 ring-surface"
        aria-hidden="true"
      >
        <Check class="size-3" stroke-width="3" />
      </span>
    </span>
    {{ label }}
  </button>
</template>
