package com.fast.statistics.domain;

import lombok.Data;

/**
 * 图表名称与数值对象(用于意图分布等分组统计)
 */
@Data
public class NameValue {
    //分组名称
    private String name;
    //分组数量
    private Long value;
}
