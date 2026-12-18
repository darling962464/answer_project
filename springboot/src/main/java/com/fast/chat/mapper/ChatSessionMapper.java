package com.fast.chat.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fast.chat.domain.ChatSession;
import org.apache.ibatis.annotations.Mapper;

/**
 * 客户会话 Mapper
 */
@Mapper
public interface ChatSessionMapper extends BaseMapper<ChatSession> {

}
