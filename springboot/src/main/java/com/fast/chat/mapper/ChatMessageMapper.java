package com.fast.chat.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fast.chat.domain.ChatMessage;
import org.apache.ibatis.annotations.Mapper;

/**
 * 客户会话消息 Mapper
 */
@Mapper
public interface ChatMessageMapper extends BaseMapper<ChatMessage> {

}
