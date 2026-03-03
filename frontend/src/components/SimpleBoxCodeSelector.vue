<template>
  <div class="simple-box-code-selector">
    <h3>简化版箱号模块代码选择器</h3>

    <div style="margin-bottom: 20px;">
      <p>模块代码数量: {{ prefixes.length }}</p>
      <p>加载状态: {{ loadingStatus }}</p>
      <button @click="loadPrefixes">加载模块代码</button>
      <button @click="setHardcodedData">设置硬编码数据</button>
      <button @click="clearData">清空数据</button>
    </div>
    
    <div style="margin-bottom: 20px;">
      <h4>Element Plus 下拉框</h4>
      <el-select v-model="selectedValue" placeholder="请选择模块代码" style="width: 300px;">
        <el-option
          v-for="prefix in prefixes"
          :key="prefix.id"
          :label="`${prefix.prefix_code} - ${prefix.rule_name}`"
          :value="prefix.prefix_code">
        </el-option>
      </el-select>
      <p>选中值: {{ selectedValue }}</p>
    </div>
    
    <div style="margin-bottom: 20px;">
      <h4>原生HTML下拉框（对比）</h4>
      <select v-model="selectedValue" style="width: 300px; padding: 8px;">
        <option value="">请选择模块代码</option>
        <option
          v-for="prefix in prefixes"
          :key="prefix.id"
          :value="prefix.prefix_code">
          {{ prefix.prefix_code }} - {{ prefix.rule_name }}
        </option>
      </select>
    </div>
    
    <div>
      <h4>原始数据</h4>
      <pre style="background: #f5f5f5; padding: 10px; max-height: 200px; overflow-y: auto;">{{ JSON.stringify(prefixes, null, 2) }}</pre>
    </div>
    
    <div v-if="error" style="color: red; margin-top: 10px;">
      <h4>错误信息</h4>
      <pre>{{ error }}</pre>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { boxCodeApi } from '@/services/box-codes'

const prefixes = ref([])
const selectedValue = ref('')
const loadingStatus = ref('未加载')
const error = ref('')

const loadPrefixes = async () => {
  try {
    loadingStatus.value = '加载中...'
    error.value = ''
    
    console.log('开始加载模块代码数据')
    const response = await boxCodeApi.getAvailablePrefixes()
    console.log('API响应:', response)

    if (response.data && response.data.success && response.data.data) {
      prefixes.value = response.data.data
      loadingStatus.value = `成功加载 ${prefixes.value.length} 个模块代码`
      ElMessage.success(`加载成功: ${prefixes.value.length} 个模块代码`)
    } else {
      throw new Error('API响应格式错误')
    }
  } catch (err) {
    console.error('加载失败:', err)
    error.value = err.message
    loadingStatus.value = '加载失败'
    ElMessage.error('加载模块代码失败')
  }
}

const setHardcodedData = () => {
  prefixes.value = [
    { id: 1, prefix_code: 'YMJ', rule_name: '预埋件' },
    { id: 2, prefix_code: 'ZJ', rule_name: '主机' },
    { id: 3, prefix_code: 'PTJ', rule_name: '配套件' },
    { id: 4, prefix_code: 'BS', rule_name: '备件' },
    { id: 5, prefix_code: 'QXT', rule_name: '氢系统' }
  ]
  loadingStatus.value = `硬编码数据设置成功 (${prefixes.value.length} 个)`
  ElMessage.success('硬编码数据设置成功')
}

const clearData = () => {
  prefixes.value = []
  selectedValue.value = ''
  loadingStatus.value = '数据已清空'
  error.value = ''
}

// 页面加载时自动尝试加载数据
loadPrefixes()
</script>

<style scoped>
.simple-box-code-selector {
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 8px;
  margin: 20px;
}

button {
  margin-right: 10px;
  padding: 8px 16px;
  background: #409eff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

button:hover {
  background: #337ecc;
}
</style>