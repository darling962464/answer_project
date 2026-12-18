package com.fast.knowledge.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeSync;
import com.fast.knowledge.domain.SyncRebuildResult;
import com.fast.knowledge.mapper.KnowledgeSyncMapper;
import com.fast.knowledge.service.AiRebuildClient;
import com.fast.knowledge.service.IKnowledgeSyncTaskService;
import com.fast.system.utils.SecurityUtils;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 知识同步任务 业务处理类
 *
 * 负责手动重建索引的编排与留痕: 成功/失败都写一条 knowledge_sync 记录。
 * 失败记录必须在抛出异常前落库, 因此 rebuildIndex 刻意不加 @Transactional:
 * 加了事务后 RuntimeException 会连带回滚失败记录, 历史里就看不到失败原因了。
 */
@Service
public class KnowledgeSyncTaskServiceImpl implements IKnowledgeSyncTaskService {
    //同步结果: 1已同步 2失败(与页面三态徽标约定一致, 0待同步不是落库值)
    private static final int STATUS_SYNCED = 1;
    private static final int STATUS_FAILED = 2;
    //失败原因入库前的最大长度, 与 knowledge_sync.error_msg 字段长度(varchar 500)一致
    private static final int ERROR_MSG_MAX_LENGTH = 500;

    @Resource
    private KnowledgeSyncMapper knowledgeSyncMapper;
    @Resource
    private AiRebuildClient aiRebuildClient;

    /**
     * 手动重建知识索引: 调 FastAPI 强制全量向量化, 并把结果写入同步记录
     * @return 重建统计(rebuilt/itemCount/faqCount/chunkCount/elapsedMs)
     */
    @Override
    public synchronized Map<String, Object> rebuildIndex() {
        //操作人: 当前登录用户的用户名(接口需登录, 一定存在登录上下文)
        String operator = SecurityUtils.getLoginUser().getUsername();

        //声明重建结果: 成功时由 FastAPI 返回, 失败时走 catch 分支
        SyncRebuildResult.RebuildData data;
        try {
            //调用 FastAPI 强制重建(force=True): 语料加载 -> 分批向量化 -> 写入 Chroma
            data = aiRebuildClient.rebuildIndex();
        } catch (RuntimeException e) {
            //失败留痕: 索引条数/FAQ条数/块条数/耗时均置0, 失败原因截断后入库
            String errorMsg = e.getMessage() == null || e.getMessage().isBlank() ? "未知错误" : e.getMessage();
            //超出字段长度时截断, 防止插入失败导致失败记录丢失
            if (errorMsg.length() > ERROR_MSG_MAX_LENGTH) {
                errorMsg = errorMsg.substring(0, ERROR_MSG_MAX_LENGTH);
            }
            KnowledgeSync failed = new KnowledgeSync();
            failed.setSyncStatus(STATUS_FAILED);
            failed.setItemCount(0);
            failed.setFaqCount(0);
            failed.setChunkCount(0);
            failed.setElapsedMs(0);
            failed.setOperator(operator);
            failed.setErrorMsg(errorMsg);
            //单条插入自带原子性: 记录落库后再向上抛, 由全局异常处理器转成 error 响应
            knowledgeSyncMapper.insert(failed);
            throw e;
        }

        //成功留痕: 索引条数/FAQ条数/块条数/耗时, 失败原因置空串(创建时间由表默认值填充)
        KnowledgeSync success = new KnowledgeSync();
        success.setSyncStatus(STATUS_SYNCED);
        success.setItemCount(data.getItemCount() == null ? 0 : data.getItemCount());
        success.setFaqCount(data.getFaqCount() == null ? 0 : data.getFaqCount());
        success.setChunkCount(data.getChunkCount() == null ? 0 : data.getChunkCount());
        success.setElapsedMs(data.getElapsedMs() == null ? 0 : data.getElapsedMs().intValue());
        success.setOperator(operator);
        success.setErrorMsg("");
        knowledgeSyncMapper.insert(success);

        //返回统计结果: 键名与知识同步页面约定一致(空库时 itemCount=0, 由 Controller 给提示)
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("rebuilt", Boolean.TRUE.equals(data.getRebuilt()));
        result.put("itemCount", success.getItemCount());
        result.put("faqCount", success.getFaqCount());
        result.put("chunkCount", success.getChunkCount());
        result.put("elapsedMs", data.getElapsedMs() == null ? 0L : data.getElapsedMs());
        return result;
    }

    /**
     * 分页查询同步历史
     * @param page 分页对象
     * @param syncStatus 同步结果(1已同步 2失败, 传 null 查全部)
     * @return 分页结果
     */
    @Override
    public Page<KnowledgeSync> selectSyncList(Page<KnowledgeSync> page, Integer syncStatus) {
        LambdaQueryWrapper<KnowledgeSync> wrapper = new LambdaQueryWrapper<>();
        //同步结果筛选: 未传时不加条件, 查全部历史
        wrapper.eq(syncStatus != null, KnowledgeSync::getSyncStatus, syncStatus);
        //按同步ID降序, 最新一次同步排在最前
        wrapper.orderByDesc(KnowledgeSync::getSyncId);
        return knowledgeSyncMapper.selectPage(page, wrapper);
    }
}
