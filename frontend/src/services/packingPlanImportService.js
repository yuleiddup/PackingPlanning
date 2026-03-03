/**
 * 装箱方案导入服务
 * 处理Excel数据导入到装箱方案的业务逻辑
 */

import api from './api'
import { parseExcelFile, cleanData } from './excelService'
import { smartColumnMapping, validateMappings, FIELD_DEFINITIONS } from './columnMappingService'

/**
 * 执行装箱方案导入
 * @param {Object} params - 导入参数
 * @returns {Promise}
 */
export async function executeImport(params) {
  const {
    file,
    importType,
    columnMappings,
    config,
    onProgress
  } = params

  try {
    // 1. 解析Excel文件
    onProgress?.({ step: 'parsing', message: '正在解析Excel文件...' })
    const { data: excelData } = await parseExcelFile(file)

    // 2. 数据转换（根据列映射）
    onProgress?.({ step: 'transforming', message: '正在转换数据格式...' })
    const transformedData = transformData(excelData, columnMappings)

    // 3. 数据验证
    onProgress?.({ step: 'validating', message: '正在验证数据...' })
    const validationResult = await validateImportData(transformedData, importType, config)

    if (!validationResult.valid) {
      throw new Error(`数据验证失败: ${validationResult.errors.join(', ')}`)
    }

    // 4. 执行导入
    onProgress?.({ step: 'importing', message: '正在导入数据...' })
    let result

    if (config.import_mode === 'create_new') {
      result = await createNewPlanFromImport(transformedData, config, importType, onProgress)
    } else {
      result = await appendToExistingPlan(transformedData, config, importType, onProgress)
    }

    onProgress?.({ step: 'completed', message: '导入完成' })
    return result
  } catch (error) {
    console.error('导入失败:', error)
    throw error
  }
}

/**
 * 数据转换（根据列映射）
 * @param {Array} excelData - Excel原始数据
 * @param {Object} columnMappings - 列映射关系
 * @returns {Array} - 转换后的数据
 */
function transformData(excelData, columnMappings) {
  return excelData.map((row, index) => {
    const transformedRow = {
      __rowIndex: row.__rowIndex || index + 2
    }

    // 根据映射关系转换字段
    Object.entries(columnMappings).forEach(([excelColumn, targetField]) => {
      if (targetField && row[excelColumn] !== undefined) {
        const fieldDef = FIELD_DEFINITIONS[targetField]
        const rawValue = row[excelColumn]

        // 根据字段类型清理数据
        if (fieldDef) {
          transformedRow[targetField] = cleanData(rawValue, fieldDef.type)
        } else {
          transformedRow[targetField] = rawValue
        }
      }
    })

    return transformedRow
  })
}

/**
 * 验证导入数据
 * @param {Array} data - 转换后的数据
 * @param {String} importType - 导入类型
 * @param {Object} config - 导入配置
 * @returns {Object} - { valid, errors, warnings, validatedData }
 */
async function validateImportData(data, importType, config) {
  const errors = []
  const warnings = []
  const validatedData = []

  for (let i = 0; i < data.length; i++) {
    const row = data[i]
    const rowErrors = []
    const rowWarnings = []
    const rowIndex = row.__rowIndex || i + 2

    // 必填字段验证
    const requiredFields = getRequiredFieldsByType(importType)
    requiredFields.forEach(field => {
      if (!row[field] || row[field] === '') {
        rowErrors.push({
          row: rowIndex,
          field,
          message: `缺少必填字段: ${FIELD_DEFINITIONS[field]?.label || field}`
        })
      }
    })

    // 数据类型验证
    Object.entries(row).forEach(([field, value]) => {
      if (field.startsWith('__')) return // 跳过内部字段

      const fieldDef = FIELD_DEFINITIONS[field]
      if (!fieldDef) return

      // 数字类型验证
      if (fieldDef.type === 'number' && value !== '' && isNaN(Number(value))) {
        rowErrors.push({
          row: rowIndex,
          field,
          message: `${fieldDef.label}必须是数字`
        })
      }

      // 数量合理性验证
      if (field === 'quantity' && config.options?.includes('validate_quantity')) {
        const qty = Number(value)
        if (qty <= 0) {
          rowErrors.push({
            row: rowIndex,
            field,
            message: '数量必须大于0'
          })
        } else if (qty > 10000) {
          rowWarnings.push({
            row: rowIndex,
            field,
            message: '数量异常大，请确认是否正确'
          })
        }
      }
    })

    // 记录验证结果
    const rowValidation = {
      ...row,
      validationStatus: rowErrors.length > 0 ? 'error' : (rowWarnings.length > 0 ? 'warning' : 'valid'),
      validationMessages: [...rowErrors, ...rowWarnings]
    }

    validatedData.push(rowValidation)

    if (rowErrors.length > 0) {
      errors.push(...rowErrors)
    }
    if (rowWarnings.length > 0) {
      warnings.push(...rowWarnings)
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    validatedData
  }
}

/**
 * 创建新方案（从导入数据）
 * @param {Array} data - 转换后的数据
 * @param {Object} config - 导入配置
 * @param {String} importType - 导入类型
 * @param {Function} onProgress - 进度回调
 * @returns {Promise}
 */
async function createNewPlanFromImport(data, config, importType, onProgress) {
  const {
    project_id,
    plan_code,
    plan_name,
    description,
    version
  } = config

  // 1. 创建方案
  onProgress?.({ step: 'creating_plan', message: '正在创建装箱方案...' })
  const planResponse = await api.post('/packing-plans', {
    project_id,
    plan_code,
    plan_name,
    description,
    version: version || 'v00',
    status: 'draft'
  })

  const planId = planResponse.data.id

  try {
    // 2. 根据导入类型处理数据
    if (importType === 'packing_list' || importType === 'full_import') {
      await importPackingListData(planId, data, config, onProgress)
    } else if (importType === 'container_list') {
      await importContainerListData(planId, data, config, onProgress)
    } else if (importType === 'materials_only') {
      await importMaterialsOnlyData(planId, data, config, onProgress)
    }

    return {
      success: true,
      planId,
      plan_code,
      plan_name,
      recordsProcessed: data.length
    }
  } catch (error) {
    // 导入失败，根据错误处理策略决定是否删除方案
    if (config.error_handling === 'rollback') {
      await api.delete(`/packing-plans/${planId}`)
    }
    throw error
  }
}

/**
 * 追加到现有方案
 * @param {Array} data - 转换后的数据
 * @param {Object} config - 导入配置
 * @param {String} importType - 导入类型
 * @param {Function} onProgress - 进度回调
 * @returns {Promise}
 */
async function appendToExistingPlan(data, config, importType, onProgress) {
  const {
    target_plan_id,
    conflict_strategy,
    create_version
  } = config

  let planId = target_plan_id

  // 如果需要创建新版本
  if (create_version) {
    onProgress?.({ step: 'creating_version', message: '正在创建新版本...' })
    const versionResponse = await api.post(`/packing-plans/${target_plan_id}/clone`, {
      plan_name: `${config.plan_name || '追加导入'}`,
      create_version: true
    })
    planId = versionResponse.data.id
  }

  // 根据导入类型追加数据
  if (importType === 'materials_only') {
    await appendMaterialsData(planId, data, conflict_strategy, onProgress)
  } else if (importType === 'packing_list') {
    await importPackingListData(planId, data, config, onProgress)
  }

  return {
    success: true,
    planId,
    recordsProcessed: data.length
  }
}

/**
 * 导入装箱清单数据
 * @param {Number} planId - 方案ID
 * @param {Array} data - 数据
 * @param {Object} config - 配置
 * @param {Function} onProgress - 进度回调
 */
async function importPackingListData(planId, data, config, onProgress) {
  const containers = new Map() // container_code -> container_id
  const materials = new Map() // material_code -> material_id

  let processedCount = 0
  const totalCount = data.length

  for (const row of data) {
    processedCount++
    onProgress?.({
      step: 'processing',
      message: `正在处理第 ${processedCount}/${totalCount} 行...`,
      current: processedCount,
      total: totalCount
    })

    const { container_code, material_code, material_name, quantity } = row

    // 创建或获取容器
    if (!containers.has(container_code)) {
      if (config.options?.includes('auto_create_containers')) {
        const containerResponse = await api.post('/containers', {
          packing_plan_id: planId,
          container_code,
          container_name: `容器-${container_code}`
        })
        containers.set(container_code, containerResponse.data.id)
      }
    }

    // 创建或获取物料
    if (!materials.has(material_code)) {
      if (config.options?.includes('auto_create_materials')) {
        const materialResponse = await api.post('/materials', {
          packing_plan_id: planId,
          material_code,
          material_name,
          quantity: quantity || 0
        })
        materials.set(material_code, materialResponse.data.id)
      }
    }

    // 创建分配关系
    if (config.options?.includes('create_assignments')) {
      const containerId = containers.get(container_code)
      const materialId = materials.get(material_code)

      if (containerId && materialId) {
        await api.post('/material-assignments', {
          packing_plan_id: planId,
          container_id: containerId,
          material_id: materialId,
          assigned_quantity: quantity || 0
        })
      }
    }
  }
}

/**
 * 导入箱件清单数据
 * @param {Number} planId - 方案ID
 * @param {Array} data - 数据
 * @param {Object} config - 配置
 * @param {Function} onProgress - 进度回调
 */
async function importContainerListData(planId, data, config, onProgress) {
  let processedCount = 0
  const totalCount = data.length

  for (const row of data) {
    processedCount++
    onProgress?.({
      step: 'processing',
      message: `正在处理第 ${processedCount}/${totalCount} 行...`,
      current: processedCount,
      total: totalCount
    })

    await api.post('/containers', {
      packing_plan_id: planId,
      container_code: row.container_code,
      container_name: row.container_name,
      length: row.length,
      width: row.width,
      height: row.height,
      net_weight: row.net_weight,
      gross_weight: row.gross_weight,
      packaging_method: row.packaging_method,
      packaging_supplier: row.packaging_supplier
    })
  }
}

/**
 * 导入物料清单数据
 * @param {Number} planId - 方案ID
 * @param {Array} data - 数据
 * @param {Object} config - 配置
 * @param {Function} onProgress - 进度回调
 */
async function importMaterialsOnlyData(planId, data, config, onProgress) {
  let processedCount = 0
  const totalCount = data.length

  for (const row of data) {
    processedCount++
    onProgress?.({
      step: 'processing',
      message: `正在处理第 ${processedCount}/${totalCount} 行...`,
      current: processedCount,
      total: totalCount
    })

    await api.post('/materials', {
      packing_plan_id: planId,
      material_code: row.material_code,
      material_name: row.material_name,
      quantity: row.quantity,
      unit: row.unit,
      weight: row.weight,
      dimensions: row.dimensions,
      remarks: row.remarks
    })
  }
}

/**
 * 追加物料数据
 * @param {Number} planId - 方案ID
 * @param {Array} data - 数据
 * @param {String} conflictStrategy - 冲突策略
 * @param {Function} onProgress - 进度回调
 */
async function appendMaterialsData(planId, data, conflictStrategy, onProgress) {
  // 获取现有物料
  const existingMaterials = await api.get(`/packing-plans/${planId}/materials`)
  const materialMap = new Map(existingMaterials.data.map(m => [m.material_code, m]))

  let processedCount = 0
  const totalCount = data.length

  for (const row of data) {
    processedCount++
    onProgress?.({
      step: 'processing',
      message: `正在处理第 ${processedCount}/${totalCount} 行...`,
      current: processedCount,
      total: totalCount
    })

    const existingMaterial = materialMap.get(row.material_code)

    if (existingMaterial) {
      // 处理冲突
      if (conflictStrategy === 'skip') {
        continue
      } else if (conflictStrategy === 'replace') {
        await api.put(`/materials/${existingMaterial.id}`, row)
      } else if (conflictStrategy === 'merge') {
        await api.put(`/materials/${existingMaterial.id}`, {
          ...row,
          quantity: (existingMaterial.quantity || 0) + (row.quantity || 0)
        })
      }
    } else {
      // 新物料，直接创建
      await api.post('/materials', {
        packing_plan_id: planId,
        ...row
      })
    }
  }
}

/**
 * 获取导入类型所需的必填字段
 * @param {String} importType - 导入类型
 * @returns {Array} - 必填字段数组
 */
function getRequiredFieldsByType(importType) {
  const requiredFieldsMap = {
    packing_list: ['container_code', 'material_code', 'material_name', 'quantity'],
    container_list: ['container_code'],
    materials_only: ['material_code', 'material_name', 'quantity'],
    full_import: ['container_code', 'material_code', 'material_name', 'quantity']
  }

  return requiredFieldsMap[importType] || []
}

export default {
  executeImport,
  transformData,
  validateImportData
}
