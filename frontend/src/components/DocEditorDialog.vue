<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useWorkspaceStore } from '@/stores/workspace'
import type { RequirementDoc } from '@/types/reqflow'

const props = defineProps<{
  modelValue: boolean
  doc: RequirementDoc | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const store = useWorkspaceStore()
const saving = ref(false)

const form = reactive({
  title: '',
  content: '',
})

watch(
  () => [props.modelValue, props.doc],
  ([open]) => {
    if (open) {
      form.title = props.doc?.title ?? ''
      form.content = props.doc?.content ?? ''
    }
  },
)

async function handleSave() {
  if (!form.title.trim()) {
    ElMessage.warning('请填写需求文档标题')
    return
  }
  saving.value = true
  try {
    if (props.doc) {
      await store.updateRequirement(props.doc.id, form.title.trim(), form.content)
      ElMessage.success('已更新需求文档')
    } else {
      await store.addRequirement(form.title.trim(), form.content)
      ElMessage.success('已添加需求文档')
    }
    emit('update:modelValue', false)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    :title="doc ? '编辑需求文档' : '新建需求文档'"
    width="660px"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <el-form label-position="top">
      <el-form-item label="文档标题">
        <el-input v-model="form.title" placeholder="例如：订单风控审核 PRD v2.0" />
      </el-form-item>
      <el-form-item label="需求正文（支持 Markdown）">
        <el-input
          v-model="form.content"
          type="textarea"
          :rows="12"
          placeholder="粘贴核心业务规则、角色权限、异常分支与演示重点，Pi 规划操作流时会完整参考此文档..."
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="handleSave">保存文档</el-button>
    </template>
  </el-dialog>
</template>
