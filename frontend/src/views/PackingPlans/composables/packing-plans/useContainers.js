/**
 * useContainers.js
 * 容器管理 Composable
 *
 * 功能：
 * - 加载和管理容器数据
 * - 容器CRUD操作
 * - 批量操作（批量生成、重编号、删除全部）
 * - 容器名称自动生成
 * - 包装选项管理
 */

import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { containerApi } from '@/services/containers'
import { settingsApi } from '@/api/settings'
import { containerPrefixApi } from '@/api/container-prefixes'
import { containerCodeRuleApi } from '@/api/container-code-rules'

/**
 * 容器管理 Composable
 * @param {Object} options - 配置选项
 * @param {Ref} options.planId - 方案ID
 * @param {Ref} options.plan - 方案对象（用于获取冻结设置和发布时间）
 * @param {Object} options.pendingChangesComposable - usePendingChanges实例
 * @param {Object} options.materialAssignmentsComposable - useMaterialAssignments实例（可选）
 * @returns {Object} 容器管理方法和状态
 */
export function useContainers({ planId, plan, pendingChangesComposable, materialAssignmentsComposable }) {
  // ========================================
  // 状态
  // ========================================
  const containers = ref([])  // 容器列表
  const selectedContainer = ref(null)  // 当前选中的容器
  const selectedContainerId = ref('')
  const loading = ref(false)
  const renumbering = ref(false)
  const deletingAll = ref(false)
  const error = ref('')

  // 包装选项
  const packagingMethods = ref([])
  const packagingSuppliers = ref([])
  const packagingOptionsLoading = ref(false)
  const packagingOptionsLoaded = ref(false)

  // 容器前缀规则
  const containerPrefixes = ref([])

  // 默认编码规则（用于动态解析）
  const defaultCodeRule = ref(null)

  // ========================================
  // 计算属性
  // ========================================

  /**
   * 容器总数
   */
  const containerCount = computed(() => containers.value.length)

  /**
   * 是否有容器
   */
  const hasContainers = computed(() => containerCount.value > 0)

  // ========================================
  // 容器名称生成算法
  // ========================================

  /**
   * 容器前缀名称映射
   */
  const PREFIX_NAMES = {
    'YMJ': '预埋件',
    'ZJ': '主机',
    'PTJ': '配套件',
    'BS': '备件',
    'FS': '工具',
    'WJ': '文件',
    'GH': '消耗材料',
    'ZCX': '主出线',
    'RE': '补发',
    'LCJ': '励磁机',
    'JDH': '集电环',
    'YXT': '油系统',
    'SXT': '水系统',
    'QXT': '氢系统',
    'QGD': '氢油水管道',
    'QYM': '氢油水预埋件',
    'LC': '励磁系统'
  }

  /**
   * 根据容器编号生成容器名称
   * @param {string} code - 容器编号 (新格式: YMJ.01_10_1.2 或 YMJ.01_10，旧格式: YMJ-01/10-1/2 或 YMJ-01/10)
   * @returns {string} 容器名称
   */
  const generateContainerName = (code) => {
    // 尝试新格式: YMJ.01_10_1.2 或 YMJ.01_10
    let match = code.match(/^([A-Z]+)\.(\d+)_(\d+)(?:_(\d+)\.(\d+))?$/)

    if (match) {
      const [, prefix, bigBoxSeq] = match
      const prefixName = PREFIX_NAMES[prefix] || prefix
      return `${prefixName}-${bigBoxSeq.padStart(2, '0')}`
    }

    // 尝试旧格式: YMJ-01/10-1/2 或 YMJ-01/10 (向后兼容)
    match = code.match(/^([A-Z]+)-(\d+)\/(\d+)(?:-(\d+)\/(\d+))?$/)

    if (match) {
      const [, prefix, bigBoxSeq] = match
      const prefixName = PREFIX_NAMES[prefix] || prefix
      return `${prefixName}-${bigBoxSeq.padStart(2, '0')}`
    }

    return '箱件' // 默认名称
  }

  // ========================================
  // 核心加载方法
  // ========================================

  /**
   * 加载容器列表
   * @param {string|number} planIdValue - 方案ID
   */
  const loadContainers = async (planIdValue = planId.value) => {
    if (!planIdValue) {
      console.warn('No plan ID provided for loading containers')
      return
    }

    loading.value = true
    error.value = ''

    try {
      const response = await containerApi.getContainers({ plan_id: planIdValue })
      containers.value = (response.data || []).map(container => ({
        ...container,
        isContainer: true,
        materials: []
      }))

      console.log(`✅ 加载了 ${containers.value.length} 个容器`)
    } catch (err) {
      console.error('加载容器失败:', err)
      error.value = err.response?.data?.detail || err.message || '加载容器失败'
      ElMessage.error('加载容器失败: ' + error.value)
    } finally {
      loading.value = false
    }
  }

  /**
   * 加载包装选项（包装方式和包装供应商）
   */
  const loadPackagingOptions = async () => {
    if (packagingOptionsLoaded.value) {
      return // 已加载，避免重复
    }

    packagingOptionsLoading.value = true

    try {
      // 并行加载包装方式和供应商
      const [methodsResponse, suppliersResponse] = await Promise.all([
        settingsApi.getPackagingMethods(),
        settingsApi.getPackagingSuppliers()
      ])

      // 提取 value 字段，转换为字符串数组
      packagingMethods.value = (methodsResponse.data || []).map(item => item.value)
      packagingSuppliers.value = (suppliersResponse.data || []).map(item => item.value)
      packagingOptionsLoaded.value = true

      console.log(`✅ 加载了 ${packagingMethods.value.length} 个包装方式, ${packagingSuppliers.value.length} 个包装供应商`)
    } catch (err) {
      console.error('加载包装选项失败:', err)
      ElMessage.warning('加载包装选项失败，将使用空列表')
      packagingMethods.value = []
      packagingSuppliers.value = []
    } finally {
      packagingOptionsLoading.value = false
    }
  }

  /**
   * 加载容器前缀规则
   */
  const loadContainerPrefixes = async () => {
    try {
      const response = await containerPrefixApi.getContainerPrefixes()
      containerPrefixes.value = response.data || []
      console.log(`✅ 加载了 ${containerPrefixes.value.length} 个容器前缀规则`)
    } catch (err) {
      console.error('加载容器前缀规则失败:', err)
      containerPrefixes.value = []
    }
  }

  /**
   * 加载默认编码规则（用于动态解析）
   */
  const loadDefaultCodeRule = async () => {
    try {
      const response = await containerCodeRuleApi.getContainerCodeRules()
      const rules = response.data || []
      // 查找默认规则
      defaultCodeRule.value = rules.find(rule => rule.is_default && rule.is_active)
      if (defaultCodeRule.value) {
        console.log(`✅ 加载默认编码规则: ${defaultCodeRule.value.name}`)
      } else {
        console.warn('⚠️ 未找到默认编码规则')
      }
    } catch (err) {
      console.error('加载默认编码规则失败:', err)
      defaultCodeRule.value = null
    }
  }

  // ========================================
  // 容器CRUD操作
  // ========================================

  /**
   * 创建单个容器（添加到待保存更改）
   * @param {Object} containerData - 容器数据
   */
  const createContainer = (containerData) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    // 生成临时ID
    const tempId = `temp_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`

    const newContainer = {
      ...containerData,
      id: tempId,
      plan_id: planId.value,
      sequence_number: containers.value.length + 1,
      isNew: true,
      isContainer: true,
      materials: []
    }

    // 添加到本地列表
    containers.value.push(newContainer)

    // 添加到待保存更改
    pendingChangesComposable.addContainerCreate(newContainer)

    ElMessage.success('容器已添加，请保存方案')
  }

  /**
   * 批量创建容器（通过BoxCodeSelector）
   * @param {Array} boxCodes - 容器编号数组
   * @param {Object} packagingInfo - 包装信息
   */
  const batchCreateContainers = async (boxCodes, packagingInfo = {}) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    if (!boxCodes || boxCodes.length === 0) {
      ElMessage.warning('没有生成容器编号')
      return
    }

    const createdContainers = []

    for (let i = 0; i < boxCodes.length; i++) {
      const tempId = `temp_${Date.now()}_${i}_${Math.random().toString(36).substr(2, 9)}`
      const containerCode = boxCodes[i]
      const containerName = generateContainerName(containerCode)

      const newContainer = {
        id: tempId,
        plan_id: planId.value,
        container_code: containerCode,
        container_name: containerName,
        sequence_number: containers.value.length + i + 1,
        packaging_method: packagingInfo.packaging_method || '',
        packaging_supplier: packagingInfo.packaging_supplier || '',
        length: packagingInfo.length || null,
        width: packagingInfo.width || null,
        height: packagingInfo.height || null,
        net_weight: packagingInfo.net_weight || null,
        gross_weight: packagingInfo.gross_weight || null,
        notes: packagingInfo.notes || '',
        isNew: true,
        isContainer: true,
        materials: []
      }

      containers.value.push(newContainer)
      pendingChangesComposable.addContainerCreate(newContainer)
      createdContainers.push(newContainer)
    }

    console.log(`✅ 批量创建了 ${boxCodes.length} 个容器，准备自动排序`)

    // 自动触发容器排序（跳过确认对话框）
    await renumberAllContainers(true)

    ElMessage.success(`批量创建了 ${boxCodes.length} 个容器并完成自动排序，请保存方案`)

    return createdContainers
  }

  /**
   * 更新容器（添加到待保存更改）
   * @param {Object} containerData - 容器更新数据
   */
  const updateContainer = (containerData) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    // 更新本地数据
    const index = containers.value.findIndex(c => c.id === containerData.id)
    if (index >= 0) {
      containers.value[index] = {
        ...containers.value[index],
        ...containerData,
        isUpdated: !containerData.id.toString().startsWith('temp_')
      }
    }

    // 添加到待保存更改
    pendingChangesComposable.addContainerUpdate(containerData)

    ElMessage.success('容器已更新，请保存方案')
  }

  /**
   * 删除容器（添加到待保存更改）
   * @param {Object} container - 要删除的容器
   * @note 确认对话框已在UI层(ContainersPanel)处理，这里直接执行删除
   */
  const deleteContainer = (container) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    // 从本地列表移除
    const index = containers.value.findIndex(c => c.id === container.id)
    if (index >= 0) {
      containers.value.splice(index, 1)
    }

    // 添加到待保存更改
    pendingChangesComposable.addContainerDelete(container)

    // 同时删除该容器的所有物料分配
    // 找到该容器内的所有物料分配
    if (materialAssignmentsComposable && materialAssignmentsComposable.allMaterialAssignments) {
      const assignmentsInContainer = materialAssignmentsComposable.allMaterialAssignments.value.filter(
        assignment => assignment.container_id === container.id
      )

      console.log(`🗑️ 删除容器 ${container.container_code}，同时删除其中的 ${assignmentsInContainer.length} 个物料分配`)

      // 将每个物料分配标记为删除
      assignmentsInContainer.forEach(assignment => {
        pendingChangesComposable.addMaterialAssignmentDelete(assignment)
      })

      // 从本地物料分配列表中移除
      materialAssignmentsComposable.allMaterialAssignments.value =
        materialAssignmentsComposable.allMaterialAssignments.value.filter(
          assignment => assignment.container_id !== container.id
        )
    }

    ElMessage.success('容器已标记删除，请保存方案')
  }

  // ========================================
  // 批量操作
  // ========================================

  /**
   * 删除所有容器
   */
  const deleteAllContainers = async () => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    if (containers.value.length === 0) {
      ElMessage.warning('当前没有容器可删除')
      return
    }

    // 确认删除
    try {
      await ElMessageBox.confirm(
        `确定要删除所有 ${containers.value.length} 个容器吗？\n\n注意：这将删除所有容器及其物料分配关系，但不会删除物料本身。\n此操作不可恢复！`,
        '危险操作',
        {
          confirmButtonText: '确定删除',
          cancelButtonText: '取消',
          type: 'error'
        }
      )
    } catch {
      return // 用户取消
    }

    deletingAll.value = true

    try {
      // 逐个添加到待删除列表
      const containerList = [...containers.value]
      let totalAssignments = 0

      for (const container of containerList) {
        // 加载并删除容器的物料分配
        if (materialAssignmentsComposable && materialAssignmentsComposable.allMaterialAssignments) {
          const assignmentsInContainer = materialAssignmentsComposable.allMaterialAssignments.value.filter(
            assignment => assignment.container_id === container.id
          )

          totalAssignments += assignmentsInContainer.length

          // 将每个物料分配标记为删除
          assignmentsInContainer.forEach(assignment => {
            pendingChangesComposable.addMaterialAssignmentDelete(assignment)
          })
        }

        // 添加容器到待删除
        pendingChangesComposable.addContainerDelete(container)
      }

      // 清空本地容器列表
      containers.value = []
      selectedContainer.value = null
      selectedContainerId.value = ''

      // 清空物料分配列表（因为所有容器都删了）
      if (materialAssignmentsComposable && materialAssignmentsComposable.allMaterialAssignments) {
        materialAssignmentsComposable.allMaterialAssignments.value = []
      }

      console.log(`🗑️ 已标记删除所有 ${containerList.length} 个容器和 ${totalAssignments} 个物料分配`)
      ElMessage.success(`已标记删除所有 ${containerList.length} 个容器（需要保存生效）`)
    } catch (err) {
      console.error('删除所有容器失败:', err)
      ElMessage.error('删除所有容器失败')
    } finally {
      deletingAll.value = false
    }
  }

  /**
   * 批量重编号所有容器
   * @param {boolean} skipConfirmation - 是否跳过确认对话框（用于自动调用）
   */
  const renumberAllContainers = async (skipConfirmation = false) => {
    if (!pendingChangesComposable) {
      console.error('PendingChanges composable not provided')
      return
    }

    if (containers.value.length === 0) {
      if (!skipConfirmation) {
        ElMessage.warning('当前没有容器可重新排号')
      }
      return
    }

    // ========================================
    // 箱号冻结逻辑
    // ========================================
    /**
     * 检查容器是否被冻结（箱号不应被修改）
     * 冻结条件：
     * 1. 方案启用了冻结设置 (freeze_container_codes = true)
     * 2. 方案已发布过 (published_at 存在)
     * 3. 容器创建时间 <= 发布时间 (容器在发布前就存在)
     */
    const isContainerFrozen = (container) => {
      const planData = plan?.value
      if (!planData) {
        console.log('[冻结检查] 方案数据不存在，不冻结')
        return false
      }

      // 检查冻结设置
      if (planData.freeze_container_codes !== true) {
        console.log(`[冻结检查] 容器 ${container.container_code}: 冻结设置未启用 (freeze_container_codes=${planData.freeze_container_codes})`)
        return false
      }

      // 检查发布时间
      if (!planData.published_at) {
        console.log(`[冻结检查] 容器 ${container.container_code}: 方案未发布过 (published_at=${planData.published_at})`)
        return false
      }

      // 检查容器创建时间
      if (!container.created_at) {
        console.log(`[冻结检查] 容器 ${container.container_code}: 无创建时间，不冻结`)
        return false
      }

      const containerCreatedAt = new Date(container.created_at)
      const planPublishedAt = new Date(planData.published_at)
      const isFrozen = containerCreatedAt <= planPublishedAt

      console.log(`[冻结检查] 容器 ${container.container_code}: created_at=${container.created_at}, published_at=${planData.published_at}, 冻结=${isFrozen}`)
      return isFrozen
    }

    // 确认重编号（如果不是自动调用）
    if (!skipConfirmation) {
      // 统计冻结的容器数量
      const frozenCount = containers.value.filter(c => isContainerFrozen(c)).length
      let confirmMessage = `确定要重新排号所有容器吗？\n\n这将按照系统设置中的箱件前缀顺序重新分配序号。`

      if (frozenCount > 0) {
        confirmMessage += `\n\n注意：有 ${frozenCount} 个容器的箱号已被冻结，其箱号将保持不变。`
      }

      try {
        await ElMessageBox.confirm(
          confirmMessage,
          '确认重新排号',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )
      } catch {
        return // 用户取消
      }
    }

    renumbering.value = true

    try {
      /**
       * 动态构建解析器
       * 根据默认编码规则的 pattern_data 生成正则表达式
       */
      const buildDynamicParser = () => {
        if (!defaultCodeRule.value?.pattern_data) {
          return null
        }

        let regexStr = '^'
        const captureMap = {} // 记录每个变量的捕获组索引
        let groupIndex = 1

        for (const item of defaultCodeRule.value.pattern_data) {
          if (item.type === 'variable') {
            // 变量：捕获1个或多个数字或字母
            const varId = item.id
            if (varId === 'prefix') {
              regexStr += '([A-Z]+)'  // 前缀：大写字母
            } else {
              regexStr += '(\\d+)'  // 其他变量：数字
            }
            captureMap[varId] = groupIndex
            groupIndex++
          } else if (item.type === 'separator') {
            // 分隔符：转义特殊字符，可选（因为cleanup可能移除）
            const separator = item.value
            const escapedSep = separator.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
            regexStr += `${escapedSep}?`  // 分隔符可选
          }
        }
        regexStr += '$'

        console.log(`[动态解析器] 正则表达式: ${regexStr}`)
        console.log(`[动态解析器] 捕获组映射:`, captureMap)

        return { regex: new RegExp(regexStr), captureMap }
      }

      /**
       * 使用动态解析器解析箱号
       */
      const parseContainerCodeDynamic = (code) => {
        const parser = buildDynamicParser()
        if (!parser) {
          return null  // 没有默认规则，使用fallback
        }

        const match = code.match(parser.regex)
        if (!match) {
          return null  // 不匹配，使用fallback
        }

        const { captureMap } = parser

        return {
          prefix: captureMap.prefix ? match[captureMap.prefix] : null,
          bigBoxSeq: captureMap.main_box_number ? parseInt(match[captureMap.main_box_number]) : null,
          totalBigBoxes: captureMap.main_box_total ? parseInt(match[captureMap.main_box_total]) : null,
          subBoxSeq: captureMap.sub_box_number ? parseInt(match[captureMap.sub_box_number]) : null,
          subBoxCount: captureMap.sub_box_total ? parseInt(match[captureMap.sub_box_total]) : null,
          hasSubBox: !!(captureMap.sub_box_number && match[captureMap.sub_box_number])
        }
      }

      /**
       * 动态生成箱号（基于默认编码规则的 pattern_data）
       * @param {object} params - 箱号参数 { prefix, main_box_number, main_box_total, sub_box_number, sub_box_total }
       * @returns {string} 生成的箱号
       */
      const generateContainerCodeDynamic = (params) => {
        if (!defaultCodeRule.value?.pattern_data) {
          return null  // 没有默认规则，使用fallback
        }

        const { prefix, main_box_number, main_box_total, sub_box_number, sub_box_total } = params
        let code = ''

        for (const item of defaultCodeRule.value.pattern_data) {
          if (item.type === 'variable') {
            const varId = item.id
            let value = ''

            switch (varId) {
              case 'prefix':
                value = prefix || ''
                break
              case 'main_box_number':
                value = main_box_number ? String(main_box_number).padStart(2, '0') : ''
                break
              case 'main_box_total':
                value = main_box_total ? String(main_box_total).padStart(2, '0') : ''
                break
              case 'sub_box_number':
                value = sub_box_number ? String(sub_box_number) : ''
                break
              case 'sub_box_total':
                value = sub_box_total ? String(sub_box_total) : ''
                break
            }

            code += value
          } else if (item.type === 'separator') {
            code += item.value
          }
        }

        // 清理多余的分隔符（连续的、末尾的）
        code = cleanupGeneratedCode(code)

        console.log(`[动态生成] 参数:`, params)
        console.log(`[动态生成] 生成箱号: ${code}`)

        return code
      }

      /**
       * 清理生成的箱号中的多余分隔符
       */
      const cleanupGeneratedCode = (code) => {
        if (!defaultCodeRule.value?.pattern_data) {
          return code
        }

        // 提取所有分隔符
        const separators = defaultCodeRule.value.pattern_data
          .filter(item => item.type === 'separator')
          .map(item => item.value)

        if (separators.length === 0) {
          return code
        }

        // 移除连续的重复分隔符
        separators.forEach(sep => {
          const escapedSep = sep.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
          const duplicatePattern = new RegExp(`${escapedSep}{2,}`, 'g')
          code = code.replace(duplicatePattern, sep)
        })

        // 移除末尾的分隔符
        separators.forEach(sep => {
          const escapedSep = sep.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
          const trailingPattern = new RegExp(`${escapedSep}+$`)
          code = code.replace(trailingPattern, '')
        })

        return code
      }

      // 解析箱号，支持多种格式：
      // 1. 优先使用默认编码规则动态解析
      // 2. Fallback到硬编码格式（向后兼容）
      const parseContainerCode = (code) => {
        // 尝试动态解析
        const dynamicResult = parseContainerCodeDynamic(code)
        if (dynamicResult) {
          console.log(`[动态解析] 成功解析: ${code}`, dynamicResult)
          return dynamicResult
        }

        // Fallback: 尝试新格式（使用 . 和 _ 分隔符）
        const newPattern = /^([A-Z]+)\.(\d+)_(\d+)(?:_(\d+)\.(\d+))?$/
        let match = code.match(newPattern)

        if (match) {
          return {
            prefix: match[1],                          // ZJ
            bigBoxSeq: parseInt(match[2]),             // 12
            totalBigBoxes: parseInt(match[3]),         // 20
            subBoxSeq: match[4] ? parseInt(match[4]) : null,   // 1 或 null
            subBoxCount: match[5] ? parseInt(match[5]) : null, // 3 或 null
            hasSubBox: !!match[4]                      // 是否有小箱
          }
        }

        // Fallback: 尝试旧格式（使用 - 和 / 分隔符）
        const oldPattern = /^([A-Z]+)-(\d+)\/(\d+)(?:-(\d+)\/(\d+))?$/
        match = code.match(oldPattern)

        if (match) {
          return {
            prefix: match[1],                          // ZJ
            bigBoxSeq: parseInt(match[2]),             // 12
            totalBigBoxes: parseInt(match[3]),         // 20
            subBoxSeq: match[4] ? parseInt(match[4]) : null,   // 1 或 null
            subBoxCount: match[5] ? parseInt(match[5]) : null, // 3 或 null
            hasSubBox: !!match[4]                      // 是否有小箱
          }
        }

        console.warn('无法解析容器编号:', code)
        return null
      }

      // 解析所有容器
      const parsedContainers = containers.value.map(container => {
        const parsed = parseContainerCode(container.container_code)
        return {
          container,
          parsed
        }
      }).filter(item => item.parsed !== null)

      // 按以下规则排序：
      // 1. 前缀的 sort_order
      // 2. 大箱序号
      // 3. 小箱序号（如果有）
      parsedContainers.sort((a, b) => {
        const aParsed = a.parsed
        const bParsed = b.parsed

        // 1. 按前缀的 sort_order 排序
        const getPrefixSortOrder = (prefix) => {
          const prefixRule = containerPrefixes.value.find(p => p.prefix === prefix)
          return prefixRule ? prefixRule.sort_order : 999999
        }

        const aSortOrder = getPrefixSortOrder(aParsed.prefix)
        const bSortOrder = getPrefixSortOrder(bParsed.prefix)

        if (aSortOrder !== bSortOrder) {
          return aSortOrder - bSortOrder
        }

        // 2. 同一前缀，按大箱序号排序
        if (aParsed.bigBoxSeq !== bParsed.bigBoxSeq) {
          return aParsed.bigBoxSeq - bParsed.bigBoxSeq
        }

        // 3. 同一大箱，按小箱序号排序
        const aSubBox = aParsed.subBoxSeq || 0
        const bSubBox = bParsed.subBoxSeq || 0
        return aSubBox - bSubBox
      })

      // 打印排序后的完整列表
      console.log('[重新排号] === 排序后的容器列表 ===')
      parsedContainers.forEach(({ container, parsed }, idx) => {
        console.log(`  [${idx}] ${container.container_code} → prefix=${parsed.prefix}, bigBox=${parsed.bigBoxSeq}, subBox=${parsed.subBoxSeq || 'N/A'}, subBoxCount=${parsed.subBoxCount || 'N/A'}`)
      })

      // 新逻辑：为每个容器分配新的大箱序号
      // 关键改进：识别"小箱组"，确保连续的小箱（1/2, 2/2）被分配到同一个大箱号
      const prefixBigBoxCounter = new Map() // Map<prefix, counter>
      const containerNewBigBoxSeq = [] // 存储每个容器的新大箱序号

      console.log('[重新排号] === 第一遍遍历：智能分组分配大箱号 ===')

      parsedContainers.forEach(({ container, parsed }, index) => {
        // 初始化前缀计数器
        if (!prefixBigBoxCounter.has(parsed.prefix)) {
          prefixBigBoxCounter.set(parsed.prefix, 0)
          console.log(`[重新排号] 初始化前缀: ${parsed.prefix}`)
        }

        let newBigBoxSeq

        if (parsed.hasSubBox) {
          // 有小箱的情况：需要判断是否是新的大箱组
          const prevIndex = index - 1

          if (prevIndex >= 0) {
            const prevItem = parsedContainers[prevIndex]
            const prevParsed = prevItem.parsed

            // 判断条件：
            // 1. 前缀相同
            // 2. 都有小箱
            // 3. 小箱总数相同
            // 4. 当前是前一个小箱序号+1（连续）
            const isSameBigBox = (
              parsed.prefix === prevParsed.prefix &&
              prevParsed.hasSubBox &&
              parsed.subBoxCount === prevParsed.subBoxCount &&
              parsed.subBoxSeq === (prevParsed.subBoxSeq + 1)
            )

            if (isSameBigBox) {
              // 与前一个属于同一个大箱，使用相同的大箱序号
              newBigBoxSeq = containerNewBigBoxSeq[prevIndex]
              console.log(`[重新排号] ${container.container_code} - 与前一个属于同一大箱组，使用大箱号: ${newBigBoxSeq}`)
            } else {
              // 新的大箱组，分配新序号
              newBigBoxSeq = prefixBigBoxCounter.get(parsed.prefix) + 1
              prefixBigBoxCounter.set(parsed.prefix, newBigBoxSeq)
              console.log(`[重新排号] ${container.container_code} - 新大箱组，分配大箱号: ${newBigBoxSeq}`)
            }
          } else {
            // 第一个容器，分配新序号
            newBigBoxSeq = prefixBigBoxCounter.get(parsed.prefix) + 1
            prefixBigBoxCounter.set(parsed.prefix, newBigBoxSeq)
            console.log(`[重新排号] ${container.container_code} - 第一个容器，分配大箱号: ${newBigBoxSeq}`)
          }
        } else {
          // 没有小箱的情况：每个都是独立的大箱
          newBigBoxSeq = prefixBigBoxCounter.get(parsed.prefix) + 1
          prefixBigBoxCounter.set(parsed.prefix, newBigBoxSeq)
          console.log(`[重新排号] ${container.container_code} - 无小箱，分配大箱号: ${newBigBoxSeq}`)
        }

        containerNewBigBoxSeq.push(newBigBoxSeq)
      })

      // 统计每个前缀的总大箱数
      const prefixTotalBigBoxes = new Map()
      prefixBigBoxCounter.forEach((count, prefix) => {
        prefixTotalBigBoxes.set(prefix, count)
      })

      // 打印分配结果
      console.log('[重新排号] === 大箱号分配结果 ===')
      prefixTotalBigBoxes.forEach((total, prefix) => {
        console.log(`  ${prefix}: 总共 ${total} 个大箱`)
      })

      // 第二遍遍历：重新生成箱号
      let updatedCount = 0
      let frozenSkippedCount = 0  // 冻结跳过的容器数量
      console.log('[重新排号] === 第二遍遍历：重新生成箱号 ===')

      parsedContainers.forEach(({ container, parsed }, index) => {
        const newSequence = index + 1

        // 获取新的大箱序号
        const newBigBoxSeq = containerNewBigBoxSeq[index]
        const totalBigBoxes = prefixTotalBigBoxes.get(parsed.prefix)

        console.log(`[重新排号] 处理: ${container.container_code}`)
        console.log(`  - 解析: prefix=${parsed.prefix}, 原大箱号=${parsed.bigBoxSeq}, 小箱=${parsed.subBoxSeq}/${parsed.subBoxCount}`)
        console.log(`  - 映射: 新大箱号=${newBigBoxSeq}, 总大箱数=${totalBigBoxes}`)

        // 重新生成 container_code（优先使用动态生成器，否则使用新格式）
        let newContainerCode

        // 尝试使用动态生成器
        const dynamicCode = generateContainerCodeDynamic({
          prefix: parsed.prefix,
          main_box_number: newBigBoxSeq,
          main_box_total: totalBigBoxes,
          sub_box_number: parsed.hasSubBox ? parsed.subBoxSeq : null,
          sub_box_total: parsed.hasSubBox ? parsed.subBoxCount : null
        })

        if (dynamicCode) {
          // 使用动态生成的箱号
          newContainerCode = dynamicCode
          console.log(`  - 使用动态生成器: ${newContainerCode}`)
        } else {
          // Fallback: 使用新格式（. 和 _ 分隔符）
          const paddedBigBoxSeq = String(newBigBoxSeq).padStart(2, '0')
          const paddedTotalBigBoxes = String(totalBigBoxes).padStart(2, '0')

          if (parsed.hasSubBox) {
            // 有小箱：ZJ.12_20_1.3 (新格式)
            newContainerCode = `${parsed.prefix}.${paddedBigBoxSeq}_${paddedTotalBigBoxes}_${parsed.subBoxSeq}.${parsed.subBoxCount}`
          } else {
            // 没有小箱：ZJ.12_20 (新格式)
            newContainerCode = `${parsed.prefix}.${paddedBigBoxSeq}_${paddedTotalBigBoxes}`
          }
          console.log(`  - 使用fallback格式: ${newContainerCode}`)
        }

        // 检查容器是否被冻结
        const frozen = isContainerFrozen(container)

        // 检查是否需要更新（分别检查序号和箱号，便于判断变更类型）
        const sequenceChanged = container.sequence_number !== newSequence
        const containerCodeChanged = !frozen && container.container_code !== newContainerCode

        // 如果容器被冻结，使用原始箱号
        const finalContainerCode = frozen ? container.container_code : newContainerCode

        const needsUpdate = sequenceChanged || containerCodeChanged

        if (needsUpdate) {
          if (frozen) {
            console.log(`  🔒 [冻结] ${container.container_code} 箱号保持不变, sequence: ${container.sequence_number} → ${newSequence}`)
          } else {
            console.log(`  ✅ 需要更新: ${container.container_code} → ${finalContainerCode}, sequence: ${container.sequence_number} → ${newSequence}`)
          }

          // 更新本地数据（保持名称不变）
          container.sequence_number = newSequence
          if (!frozen) {
            container.container_code = finalContainerCode
          }

          // 添加到待更新（明确传递原始名称，确保不会被清空）
          // 只有纯序号变化（箱号未变）才标记为系统更新，不显示在变更历史UI中
          // 如果箱号变化了，则需要在变更历史中显示
          pendingChangesComposable.addContainerUpdate({
            id: container.id,
            sequence_number: newSequence,
            container_code: finalContainerCode,
            container_name: container.container_name  // 明确保持原始名称
          }, {
            isSystemUpdate: !containerCodeChanged  // 箱号变化时需要显示在变更历史中
          })

          updatedCount++
          if (frozen) {
            frozenSkippedCount++
          }
        } else {
          console.log(`  ⏭️ 无需更新`)
        }
      })

      // 更新容器列表（按排序后的顺序）
      containers.value = parsedContainers.map(item => item.container)

      // 显示成功消息（如果不是自动调用）
      if (!skipConfirmation) {
        let message = `容器重新排号完成（更新了 ${updatedCount} 个箱件）`
        if (frozenSkippedCount > 0) {
          message += `，其中 ${frozenSkippedCount} 个箱号被冻结保持不变`
        }
        message += '，请保存方案'
        ElMessage.success(message)
      } else {
        console.log(`✅ 自动排序完成，更新了 ${updatedCount} 个箱件` + (frozenSkippedCount > 0 ? `，${frozenSkippedCount} 个冻结` : ''))
      }
    } catch (err) {
      console.error('重新排号失败:', err)
      if (!skipConfirmation) {
        ElMessage.error('重新排号失败')
      }
    } finally {
      renumbering.value = false
    }
  }

  // ========================================
  // 容器选择管理
  // ========================================

  /**
   * 选择容器
   * @param {Object} container - 容器对象
   */
  const selectContainer = (container) => {
    selectedContainer.value = container
    selectedContainerId.value = container?.id || ''
  }

  /**
   * 清除容器选择
   */
  const clearContainerSelection = () => {
    selectedContainer.value = null
    selectedContainerId.value = ''
  }

  // ========================================
  // 辅助方法
  // ========================================

  /**
   * 根据ID查找容器
   * @param {string|number} containerId
   * @returns {Object|null}
   */
  const findContainerById = (containerId) => {
    return containers.value.find(c => c.id === containerId) || null
  }

  /**
   * 刷新容器数据
   */
  const refreshContainers = async () => {
    await loadContainers()
  }

  /**
   * 获取容器的物料数量
   * @param {string|number} containerId
   * @returns {number}
   */
  const getContainerMaterialCount = (containerId) => {
    const container = findContainerById(containerId)
    return container?.materials?.length || 0
  }

  // ========================================
  // 返回公开接口
  // ========================================
  return {
    // 状态
    containers,
    selectedContainer,
    selectedContainerId,
    loading,
    renumbering,
    deletingAll,
    error,

    // 包装选项
    packagingMethods,
    packagingSuppliers,
    packagingOptionsLoading,
    packagingOptionsLoaded,

    // 容器前缀
    containerPrefixes,

    // 计算属性
    containerCount,
    hasContainers,

    // 核心加载方法
    loadContainers,
    loadPackagingOptions,
    loadContainerPrefixes,
    loadDefaultCodeRule,

    // 容器CRUD
    createContainer,
    batchCreateContainers,
    updateContainer,
    deleteContainer,

    // 批量操作
    deleteAllContainers,
    renumberAllContainers,

    // 容器选择
    selectContainer,
    clearContainerSelection,

    // 辅助方法
    findContainerById,
    refreshContainers,
    getContainerMaterialCount,
    generateContainerName
  }
}
