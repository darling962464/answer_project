package com.fast.intent.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fast.intent.domain.Intent;
import org.apache.ibatis.annotations.Mapper;

/**
 * 意图配置 Mapper
 */
@Mapper
public interface IntentMapper extends BaseMapper<Intent> {

}
