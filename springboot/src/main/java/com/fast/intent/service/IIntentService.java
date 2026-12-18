package com.fast.intent.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.intent.domain.Intent;

/**
 * 意图配置 Service接口
 */
public interface IIntentService {

    /**
     * 分页查询意图列表
     * @param page 分页对象
     * @param intent 查询参数
     * @return 分页结果
     */
    Page<Intent> selectIntentList(Page<Intent> page, Intent intent);

    /**
     * 根据意图 ID查询意图信息
     * @param intentId 意图 ID
     * @return 意图信息
     */
    Intent selectIntentByIntentId(Long intentId);

    /**
     * 新增意图
     * @param intent 意图信息
     * @return 是否新增成功
     */
    int insertIntent(Intent intent);

    /**
     * 修改意图
     * @param intent 意图信息
     * @return 是否修改成功
     */
    int updateIntent(Intent intent);

    /**
     * 删除意图
     * @param intentIds 意图 ID数组
     * @return 是否删除成功
     */
    int deleteIntentByIntentIds(Long[] intentIds);
}
