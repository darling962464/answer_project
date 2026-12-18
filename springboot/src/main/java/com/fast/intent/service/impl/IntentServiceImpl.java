package com.fast.intent.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.intent.domain.Intent;
import com.fast.intent.mapper.IntentMapper;
import com.fast.intent.service.IIntentService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.Arrays;

/**
 * 意图配置 业务处理类
 */
@Service
public class IntentServiceImpl implements IIntentService {
    //意图编码规则: 只允许小写字母、数字与下划线
    private static final String INTENT_CODE_PATTERN = "^[a-z0-9_]+$";

    @Resource
    private IntentMapper intentMapper;

    /**
     * 分页查询意图列表
     * @param page 分页对象
     * @param intent 查询参数
     * @return 分页结果
     */
    @Override
    public Page<Intent> selectIntentList(Page<Intent> page, Intent intent) {
        LambdaQueryWrapper<Intent> wrapper = new LambdaQueryWrapper<>();
        //意图编码模糊查询
        wrapper.like(StringUtils.hasText(intent.getIntentCode()),
                Intent::getIntentCode, intent.getIntentCode());
        //意图名称模糊查询
        wrapper.like(StringUtils.hasText(intent.getIntentName()),
                Intent::getIntentName, intent.getIntentName());
        //按ID升序, 保持种子数据与录入顺序
        wrapper.orderByAsc(Intent::getIntentId);
        return intentMapper.selectPage(page, wrapper);
    }

    /**
     * 根据意图 ID查询意图信息
     * @param intentId 意图 ID
     * @return 意图信息
     */
    @Override
    public Intent selectIntentByIntentId(Long intentId) {
        return intentMapper.selectById(intentId);
    }

    /**
     * 新增意图
     * @param intent 意图信息
     * @return 是否新增成功
     */
    @Override
    public int insertIntent(Intent intent) {
        //意图编码与名称必填
        if (!StringUtils.hasText(intent.getIntentCode())) {
            throw new RuntimeException("意图编码不能为空");
        }
        if (!StringUtils.hasText(intent.getIntentName())) {
            throw new RuntimeException("意图名称不能为空");
        }
        //去掉首尾空白后校验编码格式
        intent.setIntentCode(intent.getIntentCode().trim());
        intent.setIntentName(intent.getIntentName().trim());
        if (!intent.getIntentCode().matches(INTENT_CODE_PATTERN)) {
            throw new RuntimeException("意图编码仅支持小写字母、数字和下划线");
        }
        //意图编码唯一性校验
        Long count = intentMapper.selectCount(new LambdaQueryWrapper<Intent>()
                .eq(Intent::getIntentCode, intent.getIntentCode()));
        if (count != null && count > 0) {
            throw new RuntimeException("意图编码【" + intent.getIntentCode() + "】已存在");
        }
        //说明与关键词去掉首尾空白
        intent.setDescription(intent.getDescription() == null ? "" : intent.getDescription().trim());
        intent.setKeywords(intent.getKeywords() == null ? "" : intent.getKeywords().trim());
        return intentMapper.insert(intent);
    }

    /**
     * 修改意图
     * @param intent 意图信息
     * @return 是否修改成功
     */
    @Override
    public int updateIntent(Intent intent) {
        //意图 ID必填
        if (intent.getIntentId() == null) {
            throw new RuntimeException("意图 ID不能为空");
        }
        //意图编码与名称必填
        if (!StringUtils.hasText(intent.getIntentCode())) {
            throw new RuntimeException("意图编码不能为空");
        }
        if (!StringUtils.hasText(intent.getIntentName())) {
            throw new RuntimeException("意图名称不能为空");
        }
        //去掉首尾空白后校验编码格式
        intent.setIntentCode(intent.getIntentCode().trim());
        intent.setIntentName(intent.getIntentName().trim());
        if (!intent.getIntentCode().matches(INTENT_CODE_PATTERN)) {
            throw new RuntimeException("意图编码仅支持小写字母、数字和下划线");
        }
        //修改时查重需排除自身
        Long count = intentMapper.selectCount(new LambdaQueryWrapper<Intent>()
                .eq(Intent::getIntentCode, intent.getIntentCode())
                .ne(Intent::getIntentId, intent.getIntentId()));
        if (count != null && count > 0) {
            throw new RuntimeException("意图编码【" + intent.getIntentCode() + "】已存在");
        }
        //说明与关键词去掉首尾空白
        intent.setDescription(intent.getDescription() == null ? "" : intent.getDescription().trim());
        intent.setKeywords(intent.getKeywords() == null ? "" : intent.getKeywords().trim());
        return intentMapper.updateById(intent);
    }

    /**
     * 删除意图
     * @param intentIds 意图 ID数组
     * @return 是否删除成功
     */
    @Override
    public int deleteIntentByIntentIds(Long[] intentIds) {
        //批量删除意图(暂无下游引用表, 不做引用校验)
        return intentMapper.deleteBatchIds(Arrays.asList(intentIds));
    }
}
