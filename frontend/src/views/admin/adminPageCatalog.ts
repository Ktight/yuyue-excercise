export type AdminPageMaturity = 'LIVE-V2' | 'PARTIAL-LIVE-V2' | 'TARGET-V2' | 'LEGACY-V1/TARGET-V2'
export type AdminRole = 'super_admin' | 'company_admin' | 'store_manager'

export interface AdminPageDefinition {
  id: `ADM${string}`
  title: string
  eyebrow: string
  summary: string
  maturity: AdminPageMaturity
  roles: AdminRole[]
  sections: readonly string[]
  unavailable?: readonly string[]
}

const managers: AdminRole[] = ['super_admin', 'company_admin', 'store_manager']
const platform: AdminRole[] = ['super_admin']
const companyManagers: AdminRole[] = ['super_admin', 'company_admin']

export const adminPageCatalog = {
  ADM01: { id:'ADM01',title:'管理工作台',eyebrow:'经营总览',summary:'查看平台、公司或门店范围内的经营指标和待办事项。',maturity:'LIVE-V2',roles:managers,sections:['数据范围与更新时间','指标卡片区','待处理事项','快捷入口'] },
  ADM02: { id:'ADM02',title:'公司列表',eyebrow:'组织管理',summary:'查看平台公司及合同、状态和租户注册链接标识。',maturity:'LIVE-V2',roles:platform,sections:['公司列表','合同有效期','生命周期状态','刷新与空状态'] },
  ADM03: { id:'ADM03',title:'公司详情',eyebrow:'组织管理',summary:'查看公司资料、合同、注册链接标识、首次启用和下属门店。',maturity:'LIVE-V2',roles:companyManagers,sections:['公司摘要','合同与首次启用','注册链接标识','门店与教室入口'] },
  ADM04: { id:'ADM04',title:'公司创建与编辑',eyebrow:'组织管理',summary:'创建固定停用公司，或在合同与生命周期约束下编辑公司。',maturity:'LIVE-V2',roles:platform,sections:['基础资料','合同期限','启停前置条件','删除保护'] },
  ADM05: { id:'ADM05',title:'门店列表',eyebrow:'门店管理',summary:'查看当前管理范围内的门店及其启停状态。',maturity:'LIVE-V2',roles:companyManagers,sections:['门店列表','客户端范围呈现','启停状态','刷新与空状态'] },
  ADM06: { id:'ADM06',title:'门店详情',eyebrow:'门店管理',summary:'查看门店资料、结构化七天营业时间、教室和状态。',maturity:'LIVE-V2',roles:managers,sections:['门店摘要','七天营业时间','教室列表','历史只读状态'] },
  ADM07: { id:'ADM07',title:'门店创建与编辑',eyebrow:'门店管理',summary:'按星期逐日设置门店营业时段，并维护门店资料与状态。',maturity:'LIVE-V2',roles:companyManagers,sections:['基础资料','七天营业时段','启停控制','删除保护'] },
  ADM08: { id:'ADM08',title:'教室列表',eyebrow:'场地管理',summary:'查看权限范围内教室容量、设施与状态。',maturity:'LIVE-V2',roles:managers,sections:['教室列表','容量与设施','所属门店','启停状态'] },
  ADM09: { id:'ADM09',title:'教室详情',eyebrow:'场地管理',summary:'查看教室资料、设施、容量和历史状态。',maturity:'LIVE-V2',roles:managers,sections:['教室摘要','容量','设施','所属门店'] },
  ADM10: { id:'ADM10',title:'教室创建与编辑',eyebrow:'场地管理',summary:'维护教室容量、设施与状态；容量冲突时说明具体原因。',maturity:'LIVE-V2',roles:managers,sections:['所属门店','名称与设施','正整数容量','容量冲突说明'] },
  ADM11: { id:'ADM11',title:'账号列表',eyebrow:'账号管理',summary:'按姓名、手机号或角色查看当前管理范围内的账号。',maturity:'LIVE-V2',roles:managers,sections:['账号列表','姓名或手机号搜索','单角色筛选','状态与范围'] },
  ADM12: { id:'ADM12',title:'账号详情',eyebrow:'账号管理',summary:'查看账号身份、管理范围、状态和历史关系。',maturity:'TARGET-V2',roles:managers,sections:['账号身份','角色与租户范围','账号状态','历史关系'],unavailable:['完整账号详情暂未开放，请从账号列表查看现有信息。'] },
  ADM13: { id:'ADM13',title:'账号创建与编辑',eyebrow:'账号管理',summary:'当前可创建账号；每个账号只能选择一种角色，并按角色选择公司与主门店。',maturity:'PARTIAL-LIVE-V2',roles:managers,sections:['手机号与姓名','唯一角色','公司与主门店联动','学员初始权益'],unavailable:['账号编辑、停用和恢复暂未开放。'] },
  ADM14: { id:'ADM14',title:'注册申请列表',eyebrow:'注册审核',summary:'按申请人、审核状态和主门店查看当前权限范围内的注册申请。',maturity:'LIVE-V2',roles:managers,sections:['申请状态筛选','申请人和主门店','审核权限范围','终态历史'] },
  ADM15: { id:'ADM15',title:'注册申请审核',eyebrow:'注册审核',summary:'核对待审核申请并批准或拒绝；审核结论提交后不可撤回。',maturity:'LIVE-V2',roles:managers,sections:['申请详情','手机号与租户核对','初始权益','批准或拒绝结果'] },
  ADM16: { id:'ADM16',title:'教练列表',eyebrow:'人员管理',summary:'展示教练、主门店、账号状态与范围。',maturity:'TARGET-V2',roles:managers,sections:['教练列表','主门店','账号状态','范围提示'],unavailable:['独立教练名册暂未开放。'] },
  ADM17: { id:'ADM17',title:'教练详情',eyebrow:'人员管理',summary:'查看教练资料、授课场次和历史记录。',maturity:'TARGET-V2',roles:managers,sections:['身份与主门店','授课场次入口','负责学员入口','历史记录'],unavailable:['教练详情与教学汇总暂未开放。'] },
  ADM18: { id:'ADM18',title:'学员列表',eyebrow:'学员管理',summary:'按真实筛选查看学员、会员状态、主要训练师和最近上课日期。',maturity:'LIVE-V2',roles:managers,sections:['学员列表','四项公开筛选','会员状态','最近上课日期'] },
  ADM19: { id:'ADM19',title:'学员详情',eyebrow:'学员管理',summary:'查看档案、专业字段、会员权益、只读审计和体测入口。',maturity:'LIVE-V2',roles:managers,sections:['基本档案','专业健康字段','会员权益与审计','身体评估'] },
  ADM20: { id:'ADM20',title:'身体评估列表',eyebrow:'身体评估',summary:'按日期查看一名学员历次体测、录入人和真实对比。',maturity:'LIVE-V2',roles:managers,sections:['评估时间线','录入人','初始与最新对比','私有图片'] },
  ADM21: { id:'ADM21',title:'身体评估编辑',eyebrow:'身体评估',summary:'新建或修正体测，最多九张逐文件私有图片，记录不可删除。',maturity:'LIVE-V2',roles:['company_admin'],sections:['评估日期与指标','姿态字段','1–10 评分','逐文件图片上传'] },
  ADM22: { id:'ADM22',title:'会员权益编辑',eyebrow:'会员权益',summary:'办理续期、换卡或余额更正，并查看不可修改的变更记录。',maturity:'LIVE-V2',roles:managers,sections:['当前权益','变更类型','非空原因','只读审计时间线'] },
  ADM23: { id:'ADM23',title:'课程模板列表',eyebrow:'课程供给',summary:'按名称、课程类别和启停状态查看课程模板。',maturity:'LIVE-V2',roles:managers,sections:['模板列表','公开筛选','正整数费用','启停状态'] },
  ADM24: { id:'ADM24',title:'课程模板详情',eyebrow:'课程供给',summary:'查看模板内容、私有封面、容量、费用和状态。',maturity:'LIVE-V2',roles:managers,sections:['私有封面','类别与难度','时长与容量','权益成本'] },
  ADM25: { id:'ADM25',title:'课程模板创建与编辑',eyebrow:'课程供给',summary:'维护模板、正整数费用和单张私有封面。',maturity:'LIVE-V2',roles:companyManagers,sections:['目标公司','课程属性','费用与容量','私有封面上传'] },
  ADM26: { id:'ADM26',title:'排课日历',eyebrow:'排课管理',summary:'按月或周查看真实场次，并按门店、训练师和课程类型筛选。',maturity:'LIVE-V2',roles:managers,sections:['月周切换','门店与训练师筛选','场次状态','预约容量'] },
  ADM27: { id:'ADM27',title:'场次详情',eyebrow:'排课管理',summary:'查看场次快照和预约名单；整场取消使用独立场次操作。',maturity:'LIVE-V2',roles:managers,sections:['场次快照','预约名单','签到入口','整场取消边界'] },
  ADM28: { id:'ADM28',title:'单次排课编辑',eyebrow:'排课管理',summary:'新建单次排课，或按当前范围修改尚未开始的已有场次。',maturity:'LIVE-V2',roles:managers,sections:['课程模板','门店与场地','训练师与时间','容量与截止'] },
  ADM29: { id:'ADM29',title:'周期排课编辑',eyebrow:'排课管理',summary:'按起始日期、去重升序周几和 1–52 周整批创建独立场次。',maturity:'LIVE-V2',roles:managers,sections:['起始日期','周几 1–7','周数 1–52','整批冲突回滚'] },
  ADM30: { id:'ADM30',title:'预约管理',eyebrow:'预约履约',summary:'查看预约名册并为权限范围内学员代预约，明确显示会员、容量与冲突错误。',maturity:'LIVE-V2',roles:managers,sections:['预约名册','权益预占','代预约','错误原因'] },
  ADM31: { id:'ADM31',title:'签到管理',eyebrow:'预约履约',summary:'集中查看不同场次的签到进度、出勤状态和更正记录。',maturity:'TARGET-V2',roles:managers,sections:['预约名册','四种考勤状态','整批事务','更正审计'],unavailable:['当前可在授课场次内完成点名；跨场次集中管理暂未开放。'] },
  ADM32: { id:'ADM32',title:'训练规划查看',eyebrow:'教学监督',summary:'管理角色按范围只读查看规划。',maturity:'LIVE-V2',roles:managers,sections:['规划状态','日期范围','目标与重点','课次进度'] },
  ADM33: { id:'ADM33',title:'课时档案列表',eyebrow:'教学监督',summary:'按学员、场次、训练师、状态和日期监督查看一人一课一档。',maturity:'LIVE-V2',roles:managers,sections:['档案列表','学员与课程','草稿与完成','数据范围'] },
  ADM34: { id:'ADM34',title:'课时档案详情',eyebrow:'教学监督',summary:'只读查看训练内容、评语、作业和私有媒体。',maturity:'LIVE-V2',roles:managers,sections:['课程与学员','训练内容','私有媒体','训练结果'] },
  ADM35: { id:'ADM35',title:'公司共享课时模板列表',eyebrow:'教学模板',summary:'查看公司共享课时模板、课程关联、体式内容和启停状态。',maturity:'LIVE-V2',roles:managers,sections:['共享模板列表','课程模板关联','启停状态','权限范围'] },
  ADM36: { id:'ADM36',title:'公司共享课时模板编辑',eyebrow:'教学模板',summary:'创建或维护公司共享模板的体式序列、评语初稿和状态。',maturity:'LIVE-V2',roles:companyManagers,sections:['模板名称与范围','课程模板关联','体式序列','评语初稿'] },
  ADM37: { id:'ADM37',title:'学员反馈列表',eyebrow:'教学结果',summary:'按管理范围查看学员反馈。',maturity:'LIVE-V2',roles:managers,sections:['反馈列表','训练感受','课程与学员','范围提示'],unavailable:[] },
  ADM38: { id:'ADM38',title:'学员反馈详情',eyebrow:'教学结果',summary:'只读查看反馈文字和私有图片。',maturity:'LIVE-V2',roles:managers,sections:['所属课时','训练感受','评价文字','私有图片'],unavailable:[] },
  ADM39: { id:'ADM39',title:'阶段报告列表',eyebrow:'教学结果',summary:'按范围查看草稿与已发布报告。',maturity:'LIVE-V2',roles:managers,sections:['报告列表','日期范围','草稿与已发布','版本历史'],unavailable:[] },
  ADM40: { id:'ADM40',title:'阶段报告详情',eyebrow:'教学结果',summary:'只读查看冻结报告快照与版本状态。',maturity:'LIVE-V2',roles:managers,sections:['报告范围','训练快照','评估与反馈摘要','发布信息'],unavailable:[] },
} satisfies Record<string, AdminPageDefinition>

export type AdminPageId = keyof typeof adminPageCatalog
export const adminPageIds = Object.keys(adminPageCatalog) as AdminPageId[]

export const adminPagePresentation: Record<AdminPageId, { actions: readonly string[]; rules: readonly string[] }> = {
  ADM01:{actions:['查看真实指标','处理待办'],rules:['没有聚合端点时所有指标位保持禁用，不计算或展示演示数字。']},
  ADM02:{actions:['刷新公司','进入详情','新建公司'],rules:['当前列表无服务端搜索或筛选；新公司固定为 disabled。']},
  ADM03:{actions:['查看门店','创建公司管理员','进入编辑'],rules:['注册链接标识创建后不可修改；首次启用时间只读。']},
  ADM04:{actions:['创建公司','保存修改','启用或停用','条件删除'],rules:['创建请求不得传 status 或手填 registration_slug；启用需合同当日有效且至少一名正常公司管理员。']},
  ADM05:{actions:['刷新门店','进入详情','新建门店'],rules:['门店列表无 company_id 查询参数；超级管理员所需范围仅从完整响应客户端呈现。']},
  ADM06:{actions:['查看教室','进入编辑'],rules:['营业时间必须完整覆盖 mon–sun；停用对象保留历史只读。']},
  ADM07:{actions:['创建门店','保存修改','启用或停用','条件删除'],rules:['只使用 weekly_business_hours，不使用自由文本替代；门店必须停用后才可删除。']},
  ADM08:{actions:['刷新教室','进入详情','新建教室'],rules:['教室列表无 store_id 查询参数；只在当前权限范围完整响应中客户端分组。']},
  ADM09:{actions:['进入编辑','返回门店'],rules:['容量、设施、门店归属和状态来自真实详情响应。']},
  ADM10:{actions:['创建教室','保存修改','启用或停用','条件删除'],rules:['容量必须为正整数且不得低于未结束场次容量；409 原因必须保留。']},
  ADM11:{actions:['按 q 搜索','按 role 筛选','刷新账号','新建账号'],rules:['账号只有一个角色；列表无分页、排序或其他服务端筛选。']},
  ADM12:{actions:['返回账号列表'],rules:['当前无账号详情端点；不得用列表行伪装完整详情或开放编辑动作。']},
  ADM13:{actions:['创建账号','编辑账号','停用或恢复'],rules:['当前只开放创建；超级管理员创建租户账号必须显式选公司，其他管理角色由 JWT 推导公司。']},
  ADM14:{actions:['按 q 搜索','按 status 筛选','按 home_store_id 筛选','进入审核'],rules:['列表只使用 OpenAPI 声明的三个查询参数；超级管理员平台只读，公司管理员和门店经理按服务端范围审核。']},
  ADM15:{actions:['批准申请','拒绝申请'],rules:['仅 pending 可决定且终态不可恢复；批准请求只含初始权益与可选主要训练师，拒绝请求只含去空白非空 reason。']},
  ADM16:{actions:['查看教练','按范围浏览'],rules:['当前无独立教练资源端点；不得从账号列表推断授课聚合事实。']},
  ADM17:{actions:['查看授课历史','查看负责学员'],rules:['详情与聚合端点未开放；主门店不是训练师跨门店授课范围边界。']},
  ADM18:{actions:['使用四项筛选','刷新学员','新建学员','进入详情'],rules:['只使用 q、home_store_id、primary_trainer_id、membership_status；列表不分页。']},
  ADM19:{actions:['编辑档案','调整权益','查看体测','指定主要训练师'],rules:['操作按角色和对象范围显示；更换主要训练师的进行中规划冲突由后端最终判定。']},
  ADM20:{actions:['查看评估','新建评估'],rules:['评估按日期展示录入人；体测不可删除，只比较真实存在的数值。']},
  ADM21:{actions:['新建评估','保存修正','逐张上传图片'],rules:['评估日期不得晚于今天；照片最多 9 张且每文件独立上传；绝不提供删除。']},
  ADM22:{actions:['续期','换卡','余额更正'],rules:['变更类型和去空白非空原因必填；成功后刷新只读审计时间线。']},
  ADM23:{actions:['使用三项筛选','刷新模板','进入详情','新建模板'],rules:['只使用 q、category、status；门店经理只读。']},
  ADM24:{actions:['查看私有封面','进入编辑'],rules:['费用均为至少 1 的整数；私教容量固定为 1。']},
  ADM25:{actions:['创建模板','保存修改','上传或替换封面','停用后删除'],rules:['封面只保存 media 引用，不接受永久 URL；储值成本单位为人民币分。']},
  ADM26:{actions:['切换月周','按日期与门店筛选','新建单次排课','新建周期排课'],rules:['列表只使用 OpenAPI 声明的 category、ordering、starts_before、starts_from、status、store_id、trainer_id；单次与周期新建使用独立入口。']},
  ADM27:{actions:['发布场次','修改场次','取消整场','完成场次','管理单条预约'],rules:['整场取消原因去空白后必须非空；整场取消与单个 Booking 取消是不同资源动作。']},
  ADM28:{actions:['创建单次排课','保存单次场次'],rules:['单次创建提交开始与结束时间；现有场次只提交允许修改且真实发生变化的字段。']},
  ADM29:{actions:['预检查整批','生成场次'],rules:['周几为去重升序 1–7、周数 1–52、最多 366 个候选；不设计永久系列编辑。']},
  ADM30:{actions:['按场次查看名册','代学员预约','取消单个预约','查看权益预占'],rules:['管理角色按数据范围代预约或取消单条预约；预约只预占，present 或 late 后才扣减；储值枚举为 stored_value。']},
  ADM31:{actions:['批量签到','更正签到','查看统计'],rules:['批量签到为单一事务，任一失败整批回滚；更正必须填写原因。']},
  ADM32:{actions:['查看规划详情','查看进度'],rules:['管理角色始终只读；同一学员最多一份 active 规划。']},
  ADM33:{actions:['按学员查看','按场次查看','按训练师查看','按状态与日期查看'],rules:['管理角色按平台、公司或主门店范围只读；团体课仍是一名实际参与学员一份独立档案。']},
  ADM34:{actions:['查看档案','查看私有媒体','刷新媒体'],rules:['管理角色只读，不能代训练师创建、修改档案或维护媒体。']},
  ADM35:{actions:['查看共享模板','展开模板详情','新建共享模板'],rules:['门店经理只读且不显示编辑或删除动作；平台或公司管理员按公司范围管理。']},
  ADM36:{actions:['创建共享模板','保存修改','启用或停用'],rules:['仅平台或公司管理员维护公司共享模板；加载到档案后内容独立，后续修改互不影响。']},
  ADM37:{actions:['按范围查看反馈','进入详情'],rules:['管理角色只能查看，不能代学员填写。']},
  ADM38:{actions:['查看文字','查看私有图片'],rules:['每份已完成课时档案最多一份反馈，学员可改但不可删除。']},
  ADM39:{actions:['查看草稿','查看已发布报告','进入详情'],rules:['管理角色查看但不能代训练师生成或发布。']},
  ADM40:{actions:['查看冻结快照','查看版本历史'],rules:['已发布报告不可撤回或覆盖；修正通过新报告表达。']},
}

export function getAdminPageDefinition(id: AdminPageId): AdminPageDefinition {
  return adminPageCatalog[id]
}
