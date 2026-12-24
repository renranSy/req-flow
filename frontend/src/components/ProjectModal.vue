<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { FileCode2, Upload } from 'lucide-vue-next'
import { useWorkspaceStore } from '@/stores/workspace'

defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const store = useWorkspaceStore()
const creating = ref(false)
const fileInputRef = ref<HTMLInputElement | null>(null)

const form = reactive({
  name: '',
  description: '',
  prototypeName: '',
  prototypeHtml: '',
})

async function onSelectHtml(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  form.prototypeName = file.name
  form.prototypeHtml = await file.text()
  if (!form.name) {
    form.name = file.name.replace(/\.html?$/i, '')
  }
  input.value = ''
}

async function handleCreate() {
  if (!form.name.trim()) {
    ElMessage.warning('请填写项目名称')
    return
  }
  creating.value = true
  try {
    await store.createProject({
      name: form.name.trim(),
      description: form.description.trim(),
      prototypeName: form.prototypeName || 'prototype.html',
      prototypeHtml: form.prototypeHtml,
    })
    form.name = ''
    form.description = ''
    form.prototypeName = ''
    form.prototypeHtml = ''
    emit('update:modelValue', false)
    ElMessage.success('项目创建成功')
  } finally {
    creating.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    title="新建原型演示项目"
    width="520px"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form label-position="top">
      <el-form-item label="项目名称">
        <el-input v-model="form.name" placeholder="例如：B端结算工作台需求评审" />
      </el-form-item>
      <el-form-item label="项目简介（可选）">
        <el-input v-model="form.description" placeholder="说明本次需求评审涉及的核心模块" />
      </el-form-item>
      <el-form-item label="上传 HTML 原型（可选，也可稍后上传）">
        <div
          class="flex w-full items-center justify-between rounded-md border border-dashed border-[var(--rf-border-strong)] bg-[var(--rf-canvas)] px-3.5 py-3 cursor-pointer hover:border-[var(--rf-ink)]"
          @click="fileInputRef?.click()"
        >
          <div class="flex items-center gap-2 min-w-0 text-xs">
            <FileCode2 :size="16" class="shrink-0 text-[var(--rf-ink-secondary)]" />
            <span class="truncate text-[var(--rf-ink)]">
              {{ form.prototypeName || '点击选择本地 .html 原型文件' }}
            </span>
          </div>
          <el-button link size="small" class="rf-link-accent shrink-0">
            <Upload :size="12" class="mr-1" />
            <span>选择文件</span>
          </el-button>
        </div>
        <input
          ref="fileInputRef"
          type="file"
          accept=".html,.htm"
          class="hidden"
          @change="onSelectHtml"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="creating" @click="handleCreate">创建项目</el-button>
    </template>
  </el-dialog>
</template>
