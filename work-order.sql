SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for chat_message
-- ----------------------------
DROP TABLE IF EXISTS `chat_message`;
CREATE TABLE `chat_message`  (
  `message_id` int NOT NULL AUTO_INCREMENT COMMENT '消息ID',
  `session_id` int NOT NULL COMMENT '会话ID',
  `user_id` int NOT NULL COMMENT '客户ID',
  `role` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '角色(user客户 assistant AI)',
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '消息内容',
  `sources` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL COMMENT '来源引用(JSON 数组字符串, 仅AI消息)',
  `intent_code` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '意图编码',
  `intent_name` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '意图名称',
  `confidence` decimal(4, 2) NULL DEFAULT NULL COMMENT '意图置信度',
  `emotion` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '情绪(positive/neutral/negative)',
  `urgency` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '紧急度(high/medium/low)',
  `hit` tinyint NULL DEFAULT NULL COMMENT '是否命中(0否 1是)',
  `retrieval_total` int NULL DEFAULT NULL COMMENT '召回条数',
  `fallback` tinyint NULL DEFAULT NULL COMMENT '是否生成降级(0否 1是)',
  `fallback_reason` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '降级原因',
  `ai_elapsed_ms` int NULL DEFAULT NULL COMMENT 'AI耗时(毫秒)',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`message_id`) USING BTREE,
  INDEX `idx_message_session_id`(`session_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 15 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '客户会话消息' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for chat_session
-- ----------------------------
DROP TABLE IF EXISTS `chat_session`;
CREATE TABLE `chat_session`  (
  `session_id` int NOT NULL AUTO_INCREMENT COMMENT '会话ID',
  `user_id` int NOT NULL COMMENT '客户ID',
  `session_title` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '新的对话' COMMENT '会话标题',
  `session_status` tinyint NOT NULL DEFAULT 0 COMMENT '会话状态(0进行中 1已结束)',
  `message_count` int NOT NULL DEFAULT 0 COMMENT '消息条数',
  `last_message_time` datetime NULL DEFAULT NULL COMMENT '最后消息时间',
  `end_time` datetime NULL DEFAULT NULL COMMENT '结束时间',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`session_id`) USING BTREE,
  INDEX `idx_session_user_id`(`user_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 6 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '客户会话' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for intent
-- ----------------------------
DROP TABLE IF EXISTS `intent`;
CREATE TABLE `intent`  (
  `intent_id` int NOT NULL AUTO_INCREMENT COMMENT '意图ID',
  `intent_code` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '意图编码',
  `intent_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '意图名称',
  `description` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '意图说明',
  `example_questions` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL COMMENT '示例问法(JSON数组字符串)',
  `keywords` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '关键词(逗号分隔)',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`intent_id`) USING BTREE,
  UNIQUE INDEX `uk_intent_code`(`intent_code` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 6 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '意图配置' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of intent
-- ----------------------------
INSERT INTO `intent` VALUES (1, 'consult', '咨询', '售前产品咨询、功能与价格询问', '[\"你们的产品怎么收费？\", \"这个功能怎么使用？\", \"现在有优惠活动吗？\", \"支持哪些支付方式？\"]', '咨询,价格,功能,优惠,购买', '2026-11-21 11:20:50', '2026-11-21 11:20:50');
INSERT INTO `intent` VALUES (2, 'complaint', '投诉', '对服务态度、产品质量或处理结果不满意', '[\"我要投诉你们的客服\", \"服务态度太差了\", \"等了一周都没人处理\", \"我要向你们领导反映\"]', '投诉,态度,不满,举报', '2026-11-21 11:20:50', '2026-11-21 11:20:50');
INSERT INTO `intent` VALUES (3, 'refund', '退款', '退款申请、到账时效与退款进度', '[\"我要申请退款\", \"退款什么时候到账？\", \"退款流程是怎样的？\", \"退款被拒绝了怎么办？\"]', '退款,退钱,到账,原路返回', '2026-11-21 11:20:50', '2026-11-21 11:20:50');
INSERT INTO `intent` VALUES (4, 'after_sale', '售后', '退换货、维修保修等售后服务', '[\"商品坏了怎么换货？\", \"还在保修期内吗？\", \"怎么申请售后维修？\", \"退货需要自己承担运费吗？\"]', '售后,换货,维修,保修,退货', '2026-11-21 11:20:50', '2026-11-21 11:20:50');
INSERT INTO `intent` VALUES (5, 'progress', '进度查询', '订单、物流与工单处理进度查询', '[\"我的订单到哪了？\", \"帮我查一下物流\", \"工单处理得怎么样了？\", \"什么时候能发货？\"]', '进度,物流,订单,发货,查询', '2026-11-21 11:20:50', '2026-11-21 11:20:50');

-- ----------------------------
-- Table structure for knowledge_category
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_category`;
CREATE TABLE `knowledge_category`  (
  `category_id` int NOT NULL AUTO_INCREMENT COMMENT '分类ID',
  `category_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '分类名称',
  `description` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '分类描述',
  `sort_num` int NOT NULL DEFAULT 0 COMMENT '排序号',
  `status` tinyint NOT NULL DEFAULT 1 COMMENT '启停状态(1启用 0停用)',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`category_id`) USING BTREE,
  UNIQUE INDEX `category_id`(`category_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 10 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '知识分类' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of knowledge_category
-- ----------------------------
INSERT INTO `knowledge_category` VALUES (1, '售前咨询', '售前产品咨询相关问题', 1, 1, '2026-11-18 20:42:33', '2026-11-18 20:42:33');
INSERT INTO `knowledge_category` VALUES (3, '售后服务', '保修、服务支持与售后处理流程相关问题', 2, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (4, '退款退货', '退款申请、到账时效与退货相关问题', 3, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (5, '物流配送', '发货时效、运费与物流跟踪相关问题', 4, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (6, '账号与登录', '注册登录、密码找回与账号安全相关问题', 5, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (7, '支付与发票', '支付方式、支付异常与开票相关问题', 6, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (8, '产品使用', '功能操作、浏览器兼容与数据安全相关问题', 7, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_category` VALUES (9, '投诉与建议', '服务投诉、意见反馈与服务承诺相关问题', 8, 1, '2026-11-20 13:19:18', '2026-11-20 13:19:18');

-- ----------------------------
-- Table structure for knowledge_document
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_document`;
CREATE TABLE `knowledge_document`  (
  `doc_id` int NOT NULL AUTO_INCREMENT COMMENT '文档ID',
  `category_id` int NOT NULL COMMENT '分类ID',
  `doc_name` varchar(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '文档名称',
  `file_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '存储文件名',
  `file_url` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '文件访问路径',
  `file_type` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '文件类型(pdf/docx/txt/md)',
  `file_size` bigint NOT NULL DEFAULT 0 COMMENT '文件大小(字节)',
  `parse_status` tinyint NOT NULL DEFAULT 0 COMMENT '解析状态(0待解析 1解析中 2解析成功 3解析失败)',
  `chunk_count` int NOT NULL DEFAULT 0 COMMENT '切分块数',
  `error_msg` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '解析失败原因',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`doc_id`) USING BTREE,
  INDEX `idx_document_category_id`(`category_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 4 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '知识文档' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for knowledge_document_chunk
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_document_chunk`;
CREATE TABLE `knowledge_document_chunk`  (
  `chunk_id` int NOT NULL AUTO_INCREMENT COMMENT '切分块ID',
  `doc_id` int NOT NULL COMMENT '文档ID',
  `category_id` int NOT NULL COMMENT '分类ID',
  `chunk_index` int NOT NULL DEFAULT 1 COMMENT '块序号',
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '块内容',
  `char_count` int NOT NULL DEFAULT 0 COMMENT '字符数',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`chunk_id`) USING BTREE,
  INDEX `idx_chunk_doc_id`(`doc_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 7 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '知识文档切分块' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for knowledge_faq
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_faq`;
CREATE TABLE `knowledge_faq`  (
  `faq_id` int NOT NULL AUTO_INCREMENT COMMENT 'FAQ ID',
  `category_id` int NOT NULL COMMENT '分类ID',
  `question` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '问题',
  `answer` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '标准答案',
  `similar_questions` text CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL COMMENT '相似问法(JSON数组字符串)',
  `keywords` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '关键词(逗号分隔)',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`faq_id`) USING BTREE,
  INDEX `idx_faq_category_id`(`category_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 69 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '知识FAQ' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of knowledge_faq
-- ----------------------------
INSERT INTO `knowledge_faq` VALUES (1, 1, '你们的产品有哪些套餐？分别适合什么人群？', '目前提供基础版、专业版和企业版三种套餐。基础版适合个人用户日常使用；专业版面向中小团队，支持多人协作与更多高级功能；企业版支持私有化部署、定制开发与专属售后支持。可在官网套餐对比页查看详细功能差异。', '[\"有哪些套餐\", \"你们有哪些版本\", \"基础版和专业版有什么区别\"]', '套餐,版本,选择', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (2, 1, '如何购买你们的产品？', '可直接在官网选择所需套餐后点击立即购买，选择购买时长并完成支付即可开通；也可联系售前顾问协助下单。企业批量采购支持对公转账，签订合同后由顾问协助开通。', '[\"怎么购买\", \"在哪里下单\", \"如何开通\"]', '购买,下单,开通', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (3, 1, '是否支持免费试用？', '支持。注册账号后即可开通 7 天免费试用，试用期间可使用专业版全部核心功能，无需绑定支付方式。试用到期后数据会保留 30 天，可随时付费转为正式版。', '[\"可以免费试用吗\", \"试用期多久\", \"有没有体验版\"]', '试用,免费,体验', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (4, 1, '购买前可以预约产品演示吗？', '可以。您可以在官网预约演示页面填写联系方式和期望时间，售前顾问会在 1 个工作日内与您确认，并通过线上会议的方式为您演示产品功能。', '[\"能安排演示吗\", \"怎么预约演示\", \"想看产品演示\"]', '演示,预约,售前顾问', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (5, 1, '产品支持哪些设备和平台？', '产品支持 Windows、macOS 桌面客户端，iOS 与 Android 移动端，同时提供网页版，浏览器直接登录即可使用。各端数据实时同步，可跨设备无缝切换。', '[\"支持手机吗\", \"有没有Mac版\", \"可以用网页版吗\"]', '平台,设备,客户端', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (6, 1, '企业采购有优惠吗？', '支持企业批量采购，购买 10 个席位以上可享受阶梯折扣，采购数量越多单价越低。具体折扣方案可联系售前顾问获取报价单，支持签订采购合同并开具增值税专用发票。', '[\"批量购买便宜吗\", \"企业采购有折扣吗\", \"团购有优惠吗\"]', '企业采购,团购,折扣', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (7, 1, '你们的产品和其他同类产品相比有什么优势？', '我们的核心优势在于：一体化工作流减少多系统切换、开放的 API 便于与现有系统集成、7×12 小时中文客服支持，以及数据加密与权限管控满足企业合规要求。可预约演示进行针对性对比。', '[\"和竞品比有什么优势\", \"为什么选择你们\", \"产品亮点是什么\"]', '优势,对比,亮点', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (8, 1, '会员有哪些等级？不同等级有什么区别？', '会员分为普通会员、白银会员和黄金会员三个等级。等级根据累计消费金额自动升级，等级越高可享受的折扣力度、专属客服和增值服务越多。等级有效期与权益说明可在会员中心查看。', '[\"会员等级怎么划分\", \"会员有什么权益\", \"怎么升级会员\"]', '会员,等级,权益', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (9, 1, '购买后多久可以使用？', '在线支付成功后系统即时开通，通常 1 至 3 分钟内即可登录使用；对公转账订单需财务确认到账后开通，一般 1 个工作日内完成。开通成功后会同时发送通知到注册邮箱和手机。', '[\"付款后多久能开通\", \"买完马上能用吗\", \"开通需要多久\"]', '开通,生效,使用时间', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (10, 1, '是否可以定制开发或私有化部署？', '企业版支持定制开发与私有化部署。售前顾问会先评估需求范围，双方确认方案与报价后签订合同，由专属项目团队负责实施交付。私有化部署支持本地服务器和私有云环境。', '[\"能定制吗\", \"支持私有化部署吗\", \"可以部署到我们公司服务器吗\"]', '定制,私有化,部署', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (11, 3, '你们的售后服务时间是怎样的？', '在线客服服务时间为每天 9:00-21:00，全年无休；企业版客户享有 7×24 小时专属服务通道。非服务时间可提交工单，客服会在次日服务开始后优先处理。', '[\"客服几点上班\", \"晚上有人工吗\", \"周末能联系客服吗\"]', '服务时间,在线客服,工单', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (12, 3, '如何联系人工客服？', '可通过在线客服窗口输入转人工，或拨打客服热线 400-800-1234。也可以提交工单，工单提交后会生成受理编号，客服按优先级在承诺时效内响应。', '[\"怎么找人工\", \"客服电话是多少\", \"怎么联系客服\"]', '人工客服,热线,工单', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (13, 3, '产品出现故障无法使用怎么办？', '建议先尝试退出重新登录、检查网络后再试。若问题仍存在，请通过在线客服或工单反馈，并提供故障截图、发生时间和设备信息，技术团队会尽快排查。影响核心功能的故障按最高优先级处理。', '[\"系统打不开怎么办\", \"软件报错怎么办\", \"产品坏了怎么处理\"]', '故障,报错,排查', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (14, 3, '服务有效期是多久？', '标准套餐的服务有效期为购买时长，自开通之日起计算，可选 1 年或 3 年；企业版按合同约定执行。到期前 30 天系统会通过短信和邮件提醒续费，续费后服务无缝延续。', '[\"保修多久\", \"服务能用多长时间\", \"合同到期怎么办\"]', '有效期,续费,到期', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (15, 3, '超过服务期还能继续使用吗？', '服务到期后有 15 天宽限期，期间功能可正常使用但会显示续费提醒；宽限期结束后账号将转为只读状态，数据保留 90 天。完成续费后立即恢复正常使用，历史数据不受影响。', '[\"过期了还能用吗\", \"服务到期多久失效\", \"欠费会删除数据吗\"]', '过期,宽限期,数据保留', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (16, 3, '如何申请售后服务？', '登录后进入服务支持页面，选择问题类型并提交工单，填写问题描述和相关凭证即可。提交后可随时查看处理进度，客服响应后会通过站内消息和短信通知您。', '[\"售后怎么申请\", \"怎么报修\", \"提工单流程\"]', '售后服务,申请,流程', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (17, 3, '客服一般多久响应？', '在线客服平均 30 秒内接入；工单按优先级响应，紧急问题 30 分钟内响应，普通问题 2 小时内响应，咨询类问题 24 小时内回复。节假日响应时效可能略有延迟。', '[\"客服多久回复\", \"工单多久处理\", \"响应时间多长\"]', '响应,时效,工单处理', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (18, 3, '服务期间产品升级需要额外付费吗？', '服务期内的常规版本升级和功能优化均免费提供，无需额外付费。涉及全新产品线或需要定制开发的内容，会提前告知并另行报价，您可自主决定是否购买。', '[\"升级要钱吗\", \"新版本收费吗\", \"更新免费吗\"]', '升级,免费,版本更新', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (19, 3, '如何查询售后工单进度？', '登录后进入我的工单页面即可查看全部工单的处理状态、处理人和时间线记录。每条工单有唯一编号，报编号给客服也能快速查询当前进度。', '[\"工单进度怎么查\", \"怎么知道处理到哪一步了\", \"售后进度查询\"]', '工单进度,查询,状态', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (20, 3, '对售后处理结果不满意怎么办？', '可在工单详情中点击申请复核，由客服主管重新评估处理方案；也可以拨打客服热线转投诉通道反馈。复核结果会在 3 个工作日内给出，并向您说明处理依据。', '[\"售后不满意怎么办\", \"处理结果不认可\", \"怎么申请复核\"]', '复核,不满意,投诉', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (21, 4, '如何申请退款？', '登录后进入我的订单，找到对应订单点击申请退款，选择退款原因并提交。客服会在 1 个工作日内审核，审核通过后按原支付渠道退回款项。', '[\"怎么退款\", \"申请退款流程\", \"我要退钱\"]', '退款,申请,订单', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (22, 4, '退款多久能到账？', '审核通过后我们将立即发起退款。微信、支付宝渠道一般 1-3 个工作日到账；银行卡渠道一般 3-7 个工作日；对公转账退款需 5-10 个工作日，以银行处理时间为准。', '[\"退款什么时候到账\", \"退款要几天\", \"钱什么时候退回来\"]', '退款,到账,时效', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (23, 4, '哪些情况不支持退款？', '已超过退款有效期（自开通之日起 7 天）的订单、已开具并交付的定制服务、以及存在恶意使用或违规行为的账号不支持退款。具体规则以购买时确认的服务协议为准。', '[\"什么情况不能退款\", \"退款条件是什么\", \"为什么不能退款\"]', '退款,条件,限制', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (24, 4, '退款会原路退回吗？', '是的。在线支付的订单默认原路退回至支付时使用的账户；若原支付账户已注销或无法接收退款，可联系客服提供其他收款账户，经身份核验后处理。', '[\"退款退到哪里\", \"能退到别的卡吗\", \"原路退回吗\"]', '退款,原路退回,渠道', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (25, 4, '已经开具发票的订单如何退款？', '已开票订单需先完成发票冲红后才能退款。请提供发票代码和号码，客服会协助办理电子发票冲红；纸质专票需按税务要求寄回后处理，冲红完成后即可发起退款。', '[\"开了发票还能退吗\", \"发票怎么处理\", \"退款发票要退回吗\"]', '退款,发票,冲红', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (26, 4, '重复支付了怎么办？', '如因网络或操作原因导致重复扣款，请保留支付凭证并联系客服核实。经确认的多扣款项会在 1-3 个工作日内原路退回，无需您额外操作。', '[\"扣了两次钱\", \"重复扣款怎么退\", \"多付了钱怎么办\"]', '重复支付,多扣,退款', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (27, 4, '会员订阅可以中途退款吗？', '会员订阅自开通之日起 7 天内且未使用增值权益的，可申请全额退款；超过 7 天或已使用权益的订单，按剩余服务期折算退款金额。连续包月服务关闭续费后，当前计费周期内不支持退款。', '[\"会员能退吗\", \"订阅怎么取消退款\", \"包月可以退款吗\"]', '会员,订阅,退款', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (28, 4, '退款申请被拒绝怎么办？', '退款被拒时工单中会注明具体原因。如您对结论有异议，可在工单中补充凭证并申请复核，客服主管会重新审核；仍无法达成一致的，可拨打客服热线升级处理。', '[\"退款被拒\", \"为什么不给退\", \"退款失败怎么办\"]', '退款拒绝,复核,申诉', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (29, 4, '可以申请部分退款吗？', '部分退款视具体情况而定。如订单包含多个商品或服务且仅部分未使用，可在申请时说明需退款的明细，客服会根据实际使用情况核算可退金额。', '[\"能退一部分吗\", \"只退其中一个可以吗\", \"部分退款怎么算\"]', '部分退款,核算,明细', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (30, 4, '提交退款申请后多久审核？', '退款申请会在 1 个工作日内完成审核，高峰期最长不超过 2 个工作日。审核结果会通过站内消息和短信通知，您也可以在订单详情页实时查看退款进度。', '[\"退款审核多久\", \"退款要审核几天\", \"审核进度怎么查\"]', '退款审核,进度,通知', '2026-11-20 13:19:18', '2026-11-21 10:19:31');
INSERT INTO `knowledge_faq` VALUES (31, 5, '下单后多久发货？', '实物商品在每日 16:00 前付款的订单当天发出，16:00 后及节假日订单顺延至下一个工作日发出。虚拟商品（如激活码）付款成功后即时发放至订单详情页。', '[\"什么时候发货\", \"多久能寄出\", \"当天能发吗\"]', '发货,时间,虚拟商品', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (32, 5, '支持哪些配送方式？', '默认使用顺丰速运发货，部分地区支持京东物流和邮政 EMS。下单时可在结算页选择可用配送方式，偏远地区将自动匹配可送达的物流公司。', '[\"发什么快递\", \"可以指定物流吗\", \"用什么配送\"]', '配送,快递,物流公司', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (33, 5, '运费怎么计算？包邮吗？', '单笔订单满 99 元包邮（偏远地区除外）；未满 99 元收取 8 元运费。新疆、西藏等偏远地区按实际物流报价收取运费。企业批量采购订单可按合同约定免运费。', '[\"运费多少\", \"满多少包邮\", \"要邮费吗\"]', '运费,包邮,偏远地区', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (34, 5, '如何查询物流信息？', '发货后可在订单详情页点击查看物流，实时查看物流轨迹；系统也会通过短信推送运单号。如物流信息长时间未更新，可联系客服协助向承运商查询。', '[\"物流在哪看\", \"怎么查快递\", \"运单号在哪\"]', '物流查询,运单号,轨迹', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (35, 5, '物流显示已签收但没有收到货怎么办？', '请先确认是否由家人、同事或门卫代收。若确实未收到，请在 48 小时内联系客服并提供订单号和物流单号，我们会向承运商发起核查，确认丢件后将为您补发或退款。', '[\"显示签收没收到\", \"快递丢了怎么办\", \"没收到货\"]', '签收,丢件,核查', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (36, 5, '下单后可以修改收货地址吗？', '订单未发货前可在订单详情页直接修改收货地址；已发货订单无法在线修改，可联系客服尝试拦截改派，能否成功以承运商实际处理结果为准。', '[\"地址填错了怎么办\", \"能改收货地址吗\", \"发货后还能改地址吗\"]', '收货地址,修改,拦截', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (37, 5, '偏远地区可以配送吗？', '新疆、西藏、内蒙古部分地区、港澳台及海外地区暂不支持常规配送，或需选择特殊物流渠道并承担相应运费。下单时系统会根据收货地址自动提示是否可配送。', '[\"新疆能发货吗\", \"西藏送不送\", \"港澳台能配送吗\"]', '偏远地区,配送范围,港澳台', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (38, 5, '发货延迟了怎么办？', '若订单超过承诺发货时间仍未发出，可在订单详情页点击催发货，或联系客服核实仓库情况。因平台原因导致的发货延迟，您可申请补偿或无条件取消订单全额退款。', '[\"怎么还没发货\", \"发货太慢了\", \"延迟发货有补偿吗\"]', '发货延迟,催发货,补偿', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (39, 6, '忘记密码怎么办？', '在登录页点击忘记密码，输入注册手机号或邮箱获取验证码，验证通过后即可重置密码。重置链接和验证码 10 分钟内有效，请勿转发给他人。', '[\"密码忘了\", \"怎么找回密码\", \"重置密码\"]', '忘记密码,重置,验证码', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (40, 6, '如何注册账号？', '点击页面右上角注册，选择手机号或邮箱注册，填写信息并完成验证码验证即可。注册成功后建议立即完善个人资料并绑定备用邮箱，以便后续找回账号。', '[\"怎么注册\", \"新用户怎么开通\", \"注册流程\"]', '注册,账号,验证码', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (41, 6, '收不到验证码怎么办？', '请先检查手机是否开启短信拦截、信号是否正常；邮箱验证码请检查垃圾邮件箱。验证码 5 分钟内有效，若多次尝试仍收不到，可等待 60 秒后重新获取，或联系客服协助处理。', '[\"验证码没收到\", \"短信收不到\", \"验证码发不过来\"]', '验证码,短信,邮箱', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (42, 6, '账号被锁定了怎么办？', '连续 5 次输入错误密码或存在异常登录行为时账号会被临时锁定 30 分钟，稍后自动解锁。若因安全风控被锁定，请通过在线客服提交身份验证材料申请人工解锁。', '[\"账号锁了\", \"登录不了被锁定\", \"密码输错太多次\"]', '账号锁定,解锁,风控', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (43, 6, '如何修改绑定的手机号？', '登录后在账号设置-安全中心选择修改手机号，需先通过原手机号验证，再验证新手机号即可完成更换。原手机号已停用的，需联系客服提交身份证明后人工处理。', '[\"换绑手机号\", \"手机号不用了怎么改\", \"修改绑定手机\"]', '手机号,换绑,安全中心', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (44, 6, '如何注销账号？', '在账号设置-安全中心点击注销账号，通过身份验证后提交注销申请。注销前请确认无未完成订单、无余额与未开票款项。申请提交后 7 天冷静期结束正式注销，数据不可恢复。', '[\"怎么注销\", \"不想用了怎么删除账号\", \"注销流程\"]', '注销,账号,冷静期', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (45, 6, '一个账号可以多设备同时登录吗？', '同一账号支持最多 3 台设备同时在线，超出后最早登录的设备会被强制下线。团队协作场景建议为每位成员开通独立子账号，便于权限管理与操作留痕。', '[\"能同时登录几台设备\", \"多端登录可以吗\", \"子账号怎么开\"]', '多设备,登录,子账号', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (46, 6, '账号疑似被盗用怎么办？', '请立即修改密码并解绑异常设备，同时联系客服冻结账号。若发现资金或数据异常，请保留相关截图证据，我们会在核实后协助处理并升级安全策略。', '[\"账号被盗了\", \"有人用我的账号\", \"账号异常登录\"]', '盗号,安全,冻结', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (47, 7, '支持哪些支付方式？', '支持微信支付、支付宝、银联在线支付和对公转账。企业客户可申请对公转账，签订合同后在订单中获取收款账户信息，转账备注订单号便于财务快速确认。', '[\"怎么付款\", \"能用支付宝吗\", \"可以对公转账吗\"]', '支付方式,微信,对公转账', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (48, 7, '支付失败怎么办？', '请检查网络状态、账户余额与支付限额后重新尝试。若提示银行系统异常，建议更换支付方式或稍后再试；多次扣款失败但账户已扣钱的，请联系客服核实并申请退款。', '[\"付不了款\", \"支付报错\", \"扣钱了但订单没成功\"]', '支付失败,扣款,订单', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (49, 7, '如何申请开具发票？', '在我的订单中选择已支付订单点击申请开票，填写开票信息并提交。电子发票一般 1 个工作日内开具并发送至预留邮箱，纸质发票需 3-5 个工作日寄出。', '[\"怎么开发票\", \"能开票吗\", \"发票申请入口\"]', '发票,开票,电子发票', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (50, 7, '电子发票和纸质发票有什么区别？', '电子发票与纸质发票具有同等法律效力，可直接用于报销和抵扣；纸质发票需邮寄且可能有丢失风险。个人报销建议优先选择电子发票，企业增值税专用发票可按需申请纸质版。', '[\"电子发票有效吗\", \"能用于报销吗\", \"要纸质发票\"]', '电子发票,纸质发票,报销', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (51, 7, '发票信息填错了可以重开吗？', '可以。电子发票开具后 30 天内可申请重开，请在订单中点击申请重开发票并说明修改内容；已跨月的发票需先冲红再重新开具，处理时长约 1-3 个工作日。', '[\"发票开错了\", \"发票要重开\", \"开票信息填错\"]', '发票重开,冲红,信息修改', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (52, 7, '支付时提示超出限额怎么办？', '限额通常由支付渠道或发卡银行设置。建议更换支付方式、分多笔支付，或联系发卡行提升单笔限额；企业大额支付可优先选择对公转账，不受线上支付限额影响。', '[\"超过支付限额\", \"付不了大额\", \"限额怎么解除\"]', '支付限额,大额支付,发卡行', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (53, 7, '可以用公司账户对公转账吗？', '可以。下单时选择对公转账，系统会展示收款账户信息；转账时请务必备注订单号或合同编号，到账后财务会在 1 个工作日内确认并开通服务，可开具增值税专用发票。', '[\"公司转账怎么操作\", \"能打款到你们公司账户吗\", \"对公打款流程\"]', '对公转账,公司账户,合同', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (54, 7, '发票可以开哪些类目？', '发票类目根据实际购买内容开具，目前支持信息技术服务费、软件服务费、技术咨询费等类目。如企业报销对类目有特殊要求，可联系客服确认可行后进行开具。', '[\"发票能开什么内容\", \"开票类目怎么选\", \"能开技术服务费吗\"]', '发票类目,开票内容,报销', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (55, 8, '如何修改个人资料和头像？', '登录后点击右上角头像进入个人中心，在基本资料中可以修改昵称、头像、手机号等信息。头像支持 JPG 与 PNG 格式，大小不超过 5MB，修改后立即生效。', '[\"怎么改头像\", \"昵称怎么改\", \"资料修改在哪\"]', '个人资料,头像,昵称', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (56, 8, '我的数据会保存多久？可以导出吗？', '账号存续期间数据长期保存并每日备份；账号注销后数据将在 90 天内彻底删除。专业版及以上支持在数据管理页面将数据导出为 Excel 或 CSV 文件。', '[\"数据能导出吗\", \"数据保存多久\", \"怎么备份数据\"]', '数据,导出,备份', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (57, 8, '支持哪些浏览器？', '网页版推荐使用 Chrome、Edge 最新版本浏览器，Safari 建议 15 以上版本。不建议使用 IE 浏览器，可能因兼容性问题导致部分功能无法正常使用。', '[\"用什么浏览器\", \"IE能打开吗\", \"浏览器兼容性\"]', '浏览器,兼容,Chrome', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (58, 8, '如何邀请团队成员？', '管理员在团队管理中点击邀请成员，输入成员手机号或邮箱发送邀请链接，对方接受后即加入团队。可为其分配角色与权限，成员的操作均会记录在操作日志中。', '[\"怎么添加成员\", \"怎么拉人进团队\", \"子账号怎么创建\"]', '团队,邀请,权限', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (59, 8, '手机上可以使用吗？', '可以使用。我们在 iOS 和 Android 应用商店均提供官方客户端，支持核心功能；也可通过手机浏览器访问网页版。移动端与电脑端数据实时同步。', '[\"有APP吗\", \"手机能登吗\", \"移动端怎么用\"]', '手机,APP,移动端', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (60, 8, '如何查看操作记录？', '在系统设置-操作日志中可按时间、操作人、操作类型筛选查看全部操作记录，日志保留 180 天。管理员还可将日志导出，用于审计与问题追溯。', '[\"操作日志在哪\", \"怎么查谁改的\", \"有没有操作记录\"]', '操作日志,审计,追溯', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (61, 8, '系统一般什么时候更新维护？', '常规版本更新安排在每周四凌晨 2:00-4:00 进行，更新期间服务可能出现短暂不可用。涉及重大升级会提前 3 天通过站内公告和短信通知，建议提前保存工作内容。', '[\"什么时候维护\", \"系统更新时间\", \"停机维护通知\"]', '更新,维护,停机', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (62, 8, '你们如何保障数据安全？', '我们对传输数据采用 TLS 加密、存储数据加密保存，并提供角色权限、操作审计、异地备份等多层防护。平台已通过 ISO 27001 认证，企业客户可申请获取安全白皮书。', '[\"数据安全吗\", \"会不会泄露数据\", \"有什么安全措施\"]', '数据安全,加密,备份', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (63, 9, '如何投诉客服服务态度问题？', '您可在工单详情中点击投诉，或拨打客服热线转投诉通道，提供工单编号和具体情况。投诉会由服务主管在 24 小时内联系您核实处理，处理过程严格保密。', '[\"客服态度差怎么投诉\", \"我要投诉客服\", \"投诉渠道有哪些\"]', '投诉,客服,服务态度', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (64, 9, '如何提交产品建议？', '您可以在产品内点击意见反馈提交建议，或在社区建议专区发帖。建议被采纳后我们会通过站内消息通知您，并赠送积分或会员时长作为感谢。', '[\"怎么提建议\", \"有意见怎么反馈\", \"功能建议提交\"]', '建议,反馈,产品改进', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (65, 9, '投诉多久能处理完？', '投诉提交后 24 小时内会有专员与您联系确认情况，一般问题 3 个工作日内处理完毕；涉及多方核实的复杂问题最长 7 个工作日，处理进度会通过工单实时同步。', '[\"投诉处理要多久\", \"投诉多久回复\", \"投诉时效\"]', '投诉,处理时效,进度', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (66, 9, '你们的服务承诺是什么？', '我们承诺客服响应时效、故障处理时效与退款到账时效均按公示标准执行。因平台原因导致服务未达承诺标准的，将按服务协议约定给予补偿，具体可在服务协议中查看。', '[\"服务承诺有哪些\", \"有服务保障吗\", \"SLA是什么\"]', '服务承诺,补偿,协议', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (67, 9, '如何知道投诉的处理结果？', '投诉处理完成后，结果会通过工单回复、站内消息和短信同步给您，同时记录在工单时间线中。若 3 个工作日内未收到反馈，可凭投诉编号联系客服查询。', '[\"投诉结果在哪看\", \"怎么知道处理完了\", \"投诉有回复吗\"]', '投诉结果,通知,查询', '2026-11-20 13:19:18', '2026-11-20 13:19:18');
INSERT INTO `knowledge_faq` VALUES (68, 9, '对投诉处理结果不满意怎么办？', '可申请升级至服务经理复核，复核会在 5 个工作日内完成并给出最终结论；仍不认可的，可通过消费者协会或法律途径解决，我们会依法配合提供相关凭证。', '[\"投诉不满意\", \"处理结果不认可\", \"怎么升级投诉\"]', '投诉升级,复核,凭证', '2026-11-20 13:19:18', '2026-11-20 13:19:18');

-- ----------------------------
-- Table structure for knowledge_sync
-- ----------------------------
DROP TABLE IF EXISTS `knowledge_sync`;
CREATE TABLE `knowledge_sync`  (
  `sync_id` int NOT NULL AUTO_INCREMENT COMMENT '同步记录ID',
  `sync_status` tinyint NOT NULL DEFAULT 1 COMMENT '同步结果(1已同步 2失败)',
  `item_count` int NOT NULL DEFAULT 0 COMMENT '索引条数',
  `faq_count` int NOT NULL DEFAULT 0 COMMENT 'FAQ条数',
  `chunk_count` int NOT NULL DEFAULT 0 COMMENT '文档块数',
  `elapsed_ms` int NOT NULL DEFAULT 0 COMMENT '同步耗时(毫秒)',
  `error_msg` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '失败原因',
  `operator` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '操作人',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '同步时间',
  PRIMARY KEY (`sync_id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 5 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '知识同步记录' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Table structure for menu
-- ----------------------------
DROP TABLE IF EXISTS `menu`;
CREATE TABLE `menu`  (
  `menu_id` int NOT NULL AUTO_INCREMENT COMMENT '菜单ID',
  `menu_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '菜单名称',
  `parent_id` int NULL DEFAULT 0 COMMENT '父菜单ID',
  `menu_sort` int NOT NULL COMMENT '菜单排序',
  `path` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '路由地址',
  `component` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '组件路径',
  `menu_type` varchar(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '菜单类型(M目录 C菜单)',
  `icon` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '菜单图标',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`menu_id`) USING BTREE,
  UNIQUE INDEX `menu_id`(`menu_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 13 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '菜单' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of menu
-- ----------------------------
INSERT INTO `menu` VALUES (1, '系统管理', 0, 99, 'system', NULL, 'M', '系统管理', '2026-01-25 17:48:15');
INSERT INTO `menu` VALUES (2, '用户管理', 1, 1, 'users', 'system/user/index', 'C', '用户管理', '2026-01-25 17:48:16');
INSERT INTO `menu` VALUES (3, '角色管理', 1, 2, 'role', 'system/role/index', 'C', '角色管理', '2026-01-26 17:23:54');
INSERT INTO `menu` VALUES (4, '菜单管理', 1, 3, 'menu', 'system/menu/index', 'C', '菜单管理', '2026-01-26 17:25:07');
INSERT INTO `menu` VALUES (5, '首页', 0, 1, 'index', 'system/index', 'C', '首页', '2026-01-28 20:01:23');
INSERT INTO `menu` VALUES (6, '知识库', 0, 2, 'knowledge', NULL, 'M', '知识库', '2026-11-18 20:42:33');
INSERT INTO `menu` VALUES (7, '知识分类', 6, 1, 'category', 'knowledge/category/index', 'C', '知识分类', '2026-11-18 20:42:33');
INSERT INTO `menu` VALUES (8, 'FAQ管理', 6, 2, 'faq', 'knowledge/faq/index', 'C', 'FAQ管理', '2026-11-20 12:59:15');
INSERT INTO `menu` VALUES (9, '文档知识', 6, 3, 'doc', 'knowledge/doc/index', 'C', '知识库', '2026-11-20 13:29:09');
INSERT INTO `menu` VALUES (10, '检索测试', 0, 4, 'search', 'knowledge/search/index', 'C', '知识库', '2026-11-20 20:03:11');
INSERT INTO `menu` VALUES (11, '知识同步', 6, 5, 'sync', 'knowledge/sync/index', 'C', '知识库', '2026-11-20 20:35:35');
INSERT INTO `menu` VALUES (12, '意图管理', 0, 3, 'intent', 'intent/index', 'C', 'FAQ管理', '2026-11-21 11:20:50');

-- ----------------------------
-- Table structure for role
-- ----------------------------
DROP TABLE IF EXISTS `role`;
CREATE TABLE `role`  (
  `role_id` int NOT NULL AUTO_INCREMENT COMMENT '角色ID',
  `role_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '角色名称',
  `role_sort` int NOT NULL COMMENT '显示排序',
  `remark` varchar(500) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT '' COMMENT '备注',
  `create_time` datetime NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`role_id`) USING BTREE,
  UNIQUE INDEX `role_id`(`role_id` ASC) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 3 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '角色' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of role
-- ----------------------------
INSERT INTO `role` VALUES (1, 'admin', 1, '超级管理员', '2026-01-22 17:41:30');
INSERT INTO `role` VALUES (2, 'user', 2, '普通用户', '2026-01-22 17:41:49');

-- ----------------------------
-- Table structure for role_menu
-- ----------------------------
DROP TABLE IF EXISTS `role_menu`;
CREATE TABLE `role_menu`  (
  `role_id` int NOT NULL COMMENT '角色ID',
  `menu_id` int NOT NULL COMMENT '菜单ID',
  INDEX `fk_role_menu_role`(`role_id` ASC) USING BTREE,
  INDEX `fk_role_menu_menu`(`menu_id` ASC) USING BTREE,
  CONSTRAINT `fk_role_menu_menu` FOREIGN KEY (`menu_id`) REFERENCES `menu` (`menu_id`) ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT `fk_role_menu_role` FOREIGN KEY (`role_id`) REFERENCES `role` (`role_id`) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '角色菜单关联' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of role_menu
-- ----------------------------
INSERT INTO `role_menu` VALUES (1, 6);
INSERT INTO `role_menu` VALUES (1, 7);
INSERT INTO `role_menu` VALUES (1, 8);
INSERT INTO `role_menu` VALUES (1, 9);
INSERT INTO `role_menu` VALUES (1, 10);
INSERT INTO `role_menu` VALUES (1, 11);
INSERT INTO `role_menu` VALUES (1, 12);

-- ----------------------------
-- Table structure for user
-- ----------------------------
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user`  (
  `user_id` int NOT NULL AUTO_INCREMENT COMMENT '用户ID',
  `user_name` varchar(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '用户名',
  `sex` int NULL DEFAULT NULL COMMENT '用户性别(0男 1女)',
  `avatar` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL DEFAULT NULL COMMENT '头像',
  `password` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL COMMENT '密码',
  `role_id` int NOT NULL DEFAULT 2 COMMENT '角色ID',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`user_id`) USING BTREE,
  UNIQUE INDEX `user_id`(`user_id` ASC) USING BTREE,
  INDEX `fk_user_role`(`role_id` ASC) USING BTREE,
  CONSTRAINT `fk_user_role` FOREIGN KEY (`role_id`) REFERENCES `role` (`role_id`) ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE = InnoDB AUTO_INCREMENT = 3 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_bin COMMENT = '用户' ROW_FORMAT = DYNAMIC;

-- ----------------------------
-- Records of user
-- ----------------------------
INSERT INTO `user` VALUES (1, 'admin', 0, NULL, 'admin', 1, '2026-01-14 11:29:43');
INSERT INTO `user` VALUES (2, '客户演示', NULL, NULL, '123456', 2, '2026-11-21 14:38:26');

SET FOREIGN_KEY_CHECKS = 1;
