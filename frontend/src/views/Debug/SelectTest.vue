<template>
  <div class="select-test">
    <h1>Element Plus Select 测试页面</h1>
    
    <el-card style="margin-bottom: 20px;">
      <h3>基本信息</h3>
      <p>数据数量: {{ options.length }}</p>
      <p>选中值: {{ selectedValue }}</p>
      <p>Element Plus 版本: {{ elementPlusVersion }}</p>
    </el-card>
    
    <el-card style="margin-bottom: 20px;">
      <h3>操作按钮</h3>
      <el-button @click="addData">添加数据</el-button>
      <el-button @click="clearData">清空数据</el-button>
      <el-button @click="setTestData">设置测试数据</el-button>
      <el-button @click="setApiData">设置API数据</el-button>
    </el-card>
    
    <el-card style="margin-bottom: 20px;">
      <h3>Element Plus Select</h3>
      <el-select 
        v-model="selectedValue" 
        placeholder="请选择前缀" 
        style="width: 300px;"
        @change="handleChange"
        filterable
        clearable
      >
        <el-option
          v-for="option in options"
          :key="option.prefix_code"
          :label="`${option.prefix_code} - ${option.rule_name}`"
          :value="option.prefix_code"
        />
      </el-select>
    </el-card>
    
    <el-card style="margin-bottom: 20px;">
      <h3>原生Select（对比）</h3>
      <select v-model="selectedValue" style="width: 300px; padding: 8px;">
        <option value="">请选择前缀</option>
        <option 
          v-for="option in options" 
          :key="option.prefix_code"
          :value="option.prefix_code"
        >
          {{ option.prefix_code }} - {{ option.rule_name }}
        </option>
      </select>
    </el-card>
    
    <el-card>
      <h3>数据内容</h3>
      <pre>{{ JSON.stringify(options, null, 2) }}</pre>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { boxCodeApi } from '@/services/box-codes'

const options = ref([
  { id: 1, prefix_code: 'YMJ', rule_name: '预埋件' },
  { id: 2, prefix_code: 'ZJ', rule_name: '主机' },
  { id: 3, prefix_code: 'PTJ', rule_name: '配套件' }
])

const selectedValue = ref('')
const elementPlusVersion = '2.4.4'

const addData = () => {
  const newOption = {
    id: Date.now(),
    prefix_code: `NEW${Date.now()}`,
    rule_name: `新前缀${Date.now()}`
  }
  options.value.push(newOption)
  console.log('添加数据:', newOption)
  ElMessage.success('数据已添加')
}

const clearData = () => {
  options.value = []
  selectedValue.value = ''
  console.log('数据已清空')
  ElMessage.success('数据已清空')
}

const setTestData = () => {
  console.log('设置测试数据')
  options.value = [
    { id: 1, prefix_code: 'A', rule_name: '选项A' },
    { id: 2, prefix_code: 'B', rule_name: '选项B' },
    { id: 3, prefix_code: 'C', rule_name: '选项C' },
    { id: 4, prefix_code: 'D', rule_name: '选项D' },
    { id: 5, prefix_code: 'E', rule_name: '选项E' }
  ]
  console.log('测试数据已设置:', options.value)
  ElMessage.success(`测试数据设置成功（${options.value.length}个）`)
}

const setApiData = async () => {
  try {
    console.log('从API加载数据')
    const response = await boxCodeApi.getAvailablePrefixes()
    
    if (response.data && response.data.success && response.data.data) {
      options.value = response.data.data
      console.log('API数据已设置:', options.value)
      ElMessage.success(`API数据设置成功（${options.value.length}个）`)
    } else {
      throw new Error('API响应格式错误')
    }
  } catch (error) {
    console.error('加载API数据失败:', error)
    ElMessage.error('加载API数据失败')
  }
}

const handleChange = (value) => {
  console.log('选择变化:', value)
  ElMessage.info(`选择了: ${value}`)
}
</script>

<style scoped>
.select-test {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}

pre {
  background: #f5f5f5;
  padding: 10px;
  border-radius: 4px;
  max-height: 300px;
  overflow-y: auto;
}
</style>