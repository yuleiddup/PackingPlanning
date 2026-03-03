/**
 * 智能列映射服务
 * 自动识别Excel列名并映射到系统字段
 */

// 字段定义
export const FIELD_DEFINITIONS = {
  // 容器相关字段
  container_code: {
    label: '箱号',
    description: '容器编号/箱件编号',
    required: true,
    type: 'string',
    aliases: [
      '箱号', '箱件编号', '容器编号', '箱子编号', '包装编号',
      'Container Code', 'Box No', 'Package No', 'Container No'
    ]
  },
  container_name: {
    label: '箱名称',
    description: '容器名称/箱件名称',
    required: false,
    type: 'string',
    aliases: [
      '箱名称', '箱件名称', '容器名称', '箱子名称',
      'Container Name', 'Box Name', 'Package Name'
    ]
  },

  // 物料相关字段
  material_code: {
    label: '物料编号',
    description: '物料代码/零件图号/组件图号',
    required: true,
    type: 'string',
    aliases: [
      '物料编号', '物料代码', '零件图号', '组件图号', '编号', '代码',
      'Material Code', 'Part No', 'Part Number', 'Item Code', 'SKU'
    ]
  },
  material_name: {
    label: '物料名称',
    description: '物料名称/品名规格',
    required: true,
    type: 'string',
    aliases: [
      '物料名称', '名称', '品名', '品名规格', '描述',
      'Material Name', 'Item Name', 'Description', 'Name'
    ]
  },
  quantity: {
    label: '数量',
    description: '物料数量/分箱数量',
    required: true,
    type: 'number',
    aliases: [
      '数量', '总数量', '分箱数量', '计划数量', '装箱数量',
      'Quantity', 'Qty', 'Amount', 'Count', 'Total Qty'
    ]
  },
  unit: {
    label: '单位',
    description: '计量单位',
    required: false,
    type: 'string',
    aliases: [
      '单位', '计量单位', 'Unit', 'UOM', 'Unit of Measure'
    ]
  },
  weight: {
    label: '重量',
    description: '单重/重量(kg)',
    required: false,
    type: 'number',
    aliases: [
      '重量', '单重', '净重', 'Weight', 'Unit Weight', 'Net Weight'
    ]
  },
  dimensions: {
    label: '尺寸',
    description: '规格尺寸',
    required: false,
    type: 'string',
    aliases: [
      '尺寸', '规格', '规格尺寸', 'Dimensions', 'Size', 'Specs'
    ]
  },
  remarks: {
    label: '备注',
    description: '备注说明',
    required: false,
    type: 'string',
    aliases: [
      '备注', '说明', '注释', 'Remarks', 'Notes', 'Comments', 'Description'
    ]
  },

  // 零件相关
  part_drawing: {
    label: '零件图号',
    description: '零件图号',
    required: false,
    type: 'string',
    aliases: [
      '零件图号', '零件编号', 'Part Drawing', 'Part No', 'Part Number'
    ]
  },
  component_drawing: {
    label: '组件图号',
    description: '组件图号',
    required: false,
    type: 'string',
    aliases: [
      '组件图号', '组件编号', 'Component Drawing', 'Assembly Drawing'
    ]
  },
  category: {
    label: '类别',
    description: '部套/类别',
    required: false,
    type: 'string',
    aliases: [
      '类别', '部套', '分类', 'Category', 'Type', 'Class'
    ]
  },

  // 制造相关
  manufacturing_order: {
    label: '制造令',
    description: '制造令/工号',
    required: false,
    type: 'string',
    aliases: [
      '制造令', '工号', '订单号', 'Manufacturing Order', 'Work Order', 'Order No'
    ]
  },

  // 容器属性
  length: {
    label: '长(cm)',
    description: '容器长度',
    required: false,
    type: 'number',
    aliases: [
      '长', '长(cm)', '长度', 'Length', 'L'
    ]
  },
  width: {
    label: '宽(cm)',
    description: '容器宽度',
    required: false,
    type: 'number',
    aliases: [
      '宽', '宽(cm)', '宽度', 'Width', 'W'
    ]
  },
  height: {
    label: '高(cm)',
    description: '容器高度',
    required: false,
    type: 'number',
    aliases: [
      '高', '高(cm)', '高度', 'Height', 'H'
    ]
  },
  net_weight: {
    label: '净重(kg)',
    description: '容器净重',
    required: false,
    type: 'number',
    aliases: [
      '净重', '净重(kg)', 'Net Weight', 'Net Wt'
    ]
  },
  gross_weight: {
    label: '毛重(kg)',
    description: '容器毛重',
    required: false,
    type: 'number',
    aliases: [
      '毛重', '毛重(kg)', 'Gross Weight', 'Gross Wt'
    ]
  },
  packaging_method: {
    label: '包装方式',
    description: '包装方法',
    required: false,
    type: 'string',
    aliases: [
      '包装方式', '包装方法', 'Packaging Method', 'Packing Method'
    ]
  },
  packaging_supplier: {
    label: '包装供方',
    description: '包装供应商',
    required: false,
    type: 'string',
    aliases: [
      '包装供方', '供方', '供应商', 'Packaging Supplier', 'Supplier'
    ]
  },
  packing_drawing: {
    label: '装箱图图号',
    description: '装箱图编号',
    required: false,
    type: 'string',
    aliases: [
      '装箱图图号', '装箱图', 'Packing Drawing', 'Drawing No'
    ]
  },
  batch_number: {
    label: '批次',
    description: '批次号',
    required: false,
    type: 'string',
    aliases: [
      '批次', '批号', 'Batch', 'Batch Number', 'Lot No'
    ]
  }
}

/**
 * 智能列映射主函数
 */
export function smartColumnMapping(excelColumns, sampleData = [], importType = 'packing_list') {
  console.log('🔗 [智能映射] 开始分析', excelColumns.length, '列')

  const mappings = []

  excelColumns.forEach((columnName, index) => {
    const mapping = {
      excelColumn: columnName,
      targetField: null,
      confidence: 'none',
      recommendedFields: []
    }

    // 1. 完全匹配
    const exactMatch = findExactMatch(columnName)
    if (exactMatch) {
      mapping.targetField = exactMatch.field
      mapping.confidence = 'high'
      mapping.recommendedFields = [
        {
          value: exactMatch.field,
          label: FIELD_DEFINITIONS[exactMatch.field].label,
          confidence: 'high'
        }
      ]
      mappings.push(mapping)
      return
    }

    // 2. 模糊匹配
    const fuzzyMatches = findFuzzyMatches(columnName)
    if (fuzzyMatches.length > 0) {
      // 使用第一个最佳匹配
      const bestMatch = fuzzyMatches[0]
      mapping.targetField = bestMatch.field
      mapping.confidence = bestMatch.confidence

      // 添加所有匹配到推荐列表
      mapping.recommendedFields = fuzzyMatches.map(match => ({
        value: match.field,
        label: FIELD_DEFINITIONS[match.field].label,
        confidence: match.confidence
      }))
    }

    // 3. 基于示例数据的类型推断
    if (!mapping.targetField && sampleData.length > 0) {
      const sampleValues = sampleData.map(row => row[index]).filter(v => v != null)
      const typeBasedMatch = inferFieldByType(columnName, sampleValues)
      if (typeBasedMatch) {
        mapping.targetField = typeBasedMatch.field
        mapping.confidence = 'medium'
        mapping.recommendedFields.push({
          value: typeBasedMatch.field,
          label: FIELD_DEFINITIONS[typeBasedMatch.field].label,
          confidence: 'medium'
        })
      }
    }

    mappings.push(mapping)
  })

  console.log('✅ [智能映射] 完成，映射结果:', mappings.filter(m => m.targetField).length, '/', excelColumns.length)

  return mappings
}

/**
 * 完全匹配
 */
function findExactMatch(columnName) {
  const normalized = normalizeColumnName(columnName)

  for (const [fieldKey, fieldDef] of Object.entries(FIELD_DEFINITIONS)) {
    // 检查标签完全匹配
    if (normalizeColumnName(fieldDef.label) === normalized) {
      return { field: fieldKey, confidence: 'high' }
    }

    // 检查别名完全匹配
    for (const alias of fieldDef.aliases || []) {
      if (normalizeColumnName(alias) === normalized) {
        return { field: fieldKey, confidence: 'high' }
      }
    }
  }

  return null
}

/**
 * 模糊匹配
 */
function findFuzzyMatches(columnName) {
  const normalized = normalizeColumnName(columnName)
  const matches = []

  for (const [fieldKey, fieldDef] of Object.entries(FIELD_DEFINITIONS)) {
    // 检查标签包含关系
    const labelNormalized = normalizeColumnName(fieldDef.label)
    if (normalized.includes(labelNormalized) || labelNormalized.includes(normalized)) {
      matches.push({
        field: fieldKey,
        confidence: 'medium',
        score: calculateSimilarity(normalized, labelNormalized)
      })
      continue
    }

    // 检查别名包含关系
    for (const alias of fieldDef.aliases || []) {
      const aliasNormalized = normalizeColumnName(alias)
      if (normalized.includes(aliasNormalized) || aliasNormalized.includes(normalized)) {
        matches.push({
          field: fieldKey,
          confidence: 'medium',
          score: calculateSimilarity(normalized, aliasNormalized)
        })
        break
      }
    }
  }

  // 按相似度排序
  matches.sort((a, b) => b.score - a.score)

  return matches
}

/**
 * 基于示例数据推断字段类型
 */
function inferFieldByType(columnName, sampleValues) {
  if (sampleValues.length === 0) return null

  const normalized = normalizeColumnName(columnName)

  // 数字类型推断
  const numericValues = sampleValues.filter(v => !isNaN(Number(v)))
  if (numericValues.length > sampleValues.length * 0.8) {
    // 大部分是数字
    if (normalized.includes('数量') || normalized.includes('qty') || normalized.includes('quantity')) {
      return { field: 'quantity', confidence: 'medium' }
    }
    if (normalized.includes('重') || normalized.includes('weight')) {
      return { field: 'weight', confidence: 'medium' }
    }
    if (normalized.includes('长') || normalized.includes('length')) {
      return { field: 'length', confidence: 'medium' }
    }
    if (normalized.includes('宽') || normalized.includes('width')) {
      return { field: 'width', confidence: 'medium' }
    }
    if (normalized.includes('高') || normalized.includes('height')) {
      return { field: 'height', confidence: 'medium' }
    }
  }

  // 箱号格式推断 (如: YMJ-01/04-1/1)
  const boxCodePattern = /^[A-Z]+-\d{2}\/\d{2}(-\d+\/\d+)?$/
  if (sampleValues.some(v => boxCodePattern.test(String(v)))) {
    return { field: 'container_code', confidence: 'high' }
  }

  return null
}

/**
 * 标准化列名（去除空格、转小写、去除特殊字符）
 */
function normalizeColumnName(name) {
  return String(name)
    .toLowerCase()
    .trim()
    .replace(/\s+/g, '')
    .replace(/[()（）]/g, '')
}

/**
 * 计算两个字符串的相似度
 */
function calculateSimilarity(str1, str2) {
  const longer = str1.length > str2.length ? str1 : str2
  const shorter = str1.length > str2.length ? str2 : str1

  if (longer.length === 0) return 1.0

  const editDistance = levenshteinDistance(longer, shorter)
  return (longer.length - editDistance) / longer.length
}

/**
 * 计算编辑距离（Levenshtein Distance）
 */
function levenshteinDistance(str1, str2) {
  const matrix = []

  for (let i = 0; i <= str2.length; i++) {
    matrix[i] = [i]
  }

  for (let j = 0; j <= str1.length; j++) {
    matrix[0][j] = j
  }

  for (let i = 1; i <= str2.length; i++) {
    for (let j = 1; j <= str1.length; j++) {
      if (str2.charAt(i - 1) === str1.charAt(j - 1)) {
        matrix[i][j] = matrix[i - 1][j - 1]
      } else {
        matrix[i][j] = Math.min(
          matrix[i - 1][j - 1] + 1,
          matrix[i][j - 1] + 1,
          matrix[i - 1][j] + 1
        )
      }
    }
  }

  return matrix[str2.length][str1.length]
}

/**
 * 获取必填字段列表
 */
export function getRequiredFields(importType) {
  const allRequired = Object.entries(FIELD_DEFINITIONS)
    .filter(([_, def]) => def.required)
    .map(([key, _]) => key)

  // 根据导入类型过滤
  if (importType === 'container_list') {
    return ['container_code']
  } else if (importType === 'materials_only') {
    return ['material_code', 'material_name', 'quantity']
  } else {
    // packing_list
    return ['container_code', 'material_code', 'material_name', 'quantity']
  }
}

/**
 * 验证映射完整性
 */
export function validateMappings(mappings, importType) {
  const requiredFields = getRequiredFields(importType)
  const mappedFields = Object.values(mappings)

  const missing = requiredFields.filter(field => !mappedFields.includes(field))

  return {
    valid: missing.length === 0,
    missing,
    message: missing.length > 0
      ? `缺少必填字段映射: ${missing.map(f => FIELD_DEFINITIONS[f].label).join(', ')}`
      : '所有必填字段已映射'
  }
}
