package com.fast.knowledge.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.fast.knowledge.domain.KnowledgeSync;
import com.fast.knowledge.domain.SyncIndexStatus;
import com.fast.knowledge.mapper.KnowledgeSyncMapper;
import com.fast.knowledge.service.AiSyncClient;
import com.fast.knowledge.service.IKnowledgeSyncService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;

import java.text.SimpleDateFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 知识同步 业务处理类
 */
@Service
public class KnowledgeSyncServiceImpl implements IKnowledgeSyncService {
    //参与指纹比对的 5 个键: 与 KnowledgeSyncMapper.xml 的统计别名、FastAPI 语料指纹的键逐一对应
    //itemCount 需要展开 FAQ 候选才能算出, embeddingModel 属于索引侧配置, 均不参与比对
    private static final List<String> FINGERPRINT_KEYS = List.of(
            "faqCount", "faqMaxUpdateTime", "chunkCount", "chunkMaxUpdateTime", "maxChunkId");
    //同步状态: 0待同步 1已同步 2失败(与页面三态徽标约定一致)
    private static final int STATUS_PENDING = 0;
    private static final int STATUS_SYNCED = 1;
    private static final int STATUS_FAILED = 2;

    @Resource
    private KnowledgeSyncMapper knowledgeSyncMapper;
    @Resource
    private AiSyncClient aiSyncClient;

    /**
     * 查询知识同步状态
     * @return 状态、AI 可用性、条数与最近一次同步记录信息
     */
    @Override
    public Map<String, Object> selectSyncStatus() {
        //1. MySQL 侧语料指纹: FAQ/块条数与最大更新时间、最大块ID(一条 SQL 出 5 个标量)
        Map<String, Object> corpus = knowledgeSyncMapper.selectCorpusStats();
        //2. 最近一条同步记录: 失败判断与上次同步信息都取自它(从未同步时为 null)
        KnowledgeSync lastSync = knowledgeSyncMapper.selectOne(
                new LambdaQueryWrapper<KnowledgeSync>()
                        .orderByDesc(KnowledgeSync::getSyncId) //按主键降序, 第一条即最新
                        .last("limit 1")); //只取一条, 避免全量拉取历史

        //最近一次同步是否失败: 从未同步或最近一次成功都为 false
        boolean lastFailed = lastSync != null && Integer.valueOf(STATUS_FAILED).equals(lastSync.getSyncStatus());

        //3. FastAPI 侧索引状态: 不可达时降级为"索引状态未知", 不向上抛异常
        boolean aiAvailable = true;
        SyncIndexStatus.IndexData index = null;
        try {
            index = aiSyncClient.indexStatus();
        } catch (RuntimeException e) {
            //连接失败/超时/业务错误: 统一按 AI 不可用处理, 由页面提示"索引状态未知"
            aiAvailable = false;
        }

        //4. 指纹比对: 5 个语料键与索引指纹归一化后逐一比较, 全部一致才算已同步
        boolean fingerprintMatched = false;
        if (aiAvailable && Boolean.TRUE.equals(index.getBuilt()) && corpus != null && index.getFingerprint() != null) {
            fingerprintMatched = true;
            for (String key : FINGERPRINT_KEYS) {
                //语料侧取值归一化: null转空串, 数字统一按 long 值(消除 Long/Integer 类型差异)
                Object corpusValue = corpus.get(key);
                String corpusText = corpusValue == null ? ""
                        : (corpusValue instanceof Number number ? String.valueOf(number.longValue()) : corpusValue.toString());
                //索引侧取值归一化: 条数为整数, FAQ/块的最大更新时间为字符串
                Object indexValue = index.getFingerprint().get(key);
                String indexText = indexValue == null ? ""
                        : (indexValue instanceof Number number ? String.valueOf(number.longValue()) : indexValue.toString());
                if (!corpusText.equals(indexText)) {
                    fingerprintMatched = false;
                    break;
                }
            }
        }

        //5. 计算同步状态: 指纹全部一致优先判已同步; 否则最近一次失败即失败, 其余待同步
        int syncStatus;
        if (!aiAvailable) {
            //AI 服务不可达: 无法比对指纹, 只按最近一次同步结果判断
            syncStatus = lastFailed ? STATUS_FAILED : STATUS_PENDING;
        } else if (!Boolean.TRUE.equals(index.getBuilt())) {
            //索引尚未构建: 无论历史记录如何都处于待同步
            syncStatus = STATUS_PENDING;
        } else if (fingerprintMatched) {
            //5 个语料键与索引指纹完全一致: 知识库与索引已同步
            syncStatus = STATUS_SYNCED;
        } else {
            //语料有变化: 最近一次重建失败则提示失败, 否则提示待同步
            syncStatus = lastFailed ? STATUS_FAILED : STATUS_PENDING;
        }

        //6. 上次同步时间格式化, 无记录或时间为空时展示空串
        String lastSyncTime = "";
        if (lastSync != null && lastSync.getCreateTime() != null) {
            lastSyncTime = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(lastSync.getCreateTime());
        }

        //7. 组装返回结构(键名与知识同步页面约定一致)
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("syncStatus", syncStatus); //0待同步 1已同步 2失败
        result.put("statusName", syncStatus == STATUS_SYNCED ? "已同步"
                : (syncStatus == STATUS_FAILED ? "失败" : "待同步")); //三态的中文名称
        result.put("aiAvailable", aiAvailable); //AI 服务是否可用(不可达时页面提示状态未知)
        //索引条数只在索引可读时才有意义, 不可达或字段缺失时给 0
        result.put("itemCount", aiAvailable && index.getItemCount() != null ? index.getItemCount() : 0);
        result.put("faqCount", corpus.get("faqCount")); //FAQ 条数(语料概况)
        result.put("chunkCount", corpus.get("chunkCount")); //已解析文档块数(语料概况)
        result.put("lastSyncTime", lastSyncTime); //上次同步时间
        result.put("lastElapsedMs", lastSync == null ? 0 : lastSync.getElapsedMs()); //上次同步耗时(毫秒)
        result.put("lastOperator", lastSync == null || lastSync.getOperator() == null ? "" : lastSync.getOperator()); //上次操作人
        result.put("lastErrorMsg", lastSync == null || lastSync.getErrorMsg() == null ? "" : lastSync.getErrorMsg()); //上次失败原因
        return result;
    }
}
