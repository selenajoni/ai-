-- =====================================================================
--  智衡 · AI 三场景决策台  —— MySQL 建库建表脚本
--  可直接在 MySQL 客户端手工执行（满足“可手工创建数据库及数据表”的要求）。
--  程序首次运行时也会自动建库建表，二者等价。
-- =====================================================================

CREATE DATABASE IF NOT EXISTS `ai_three_scenes`
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `ai_three_scenes`;

-- ---------------------------------------------------------------------
-- 场景1：学生群体划分（聚类结果）
--   sno=学号(主键)  chinese/math=成绩  cluster_id=簇号  group_label=群体标签
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `students` (
  `sno`         INT           NOT NULL COMMENT '学号(主键)',
  `chinese`     DOUBLE        NULL     COMMENT '语文成绩',
  `math`        DOUBLE        NULL     COMMENT '数学成绩',
  `cluster_id`  INT           NULL     COMMENT '聚类簇号 0..3',
  `group_label` VARCHAR(32)   NULL     COMMENT '群体标签(全面优秀型/理科优势型/文科优势型/待提升型)',
  `created_at`  TIMESTAMP     NULL     DEFAULT CURRENT_TIMESTAMP COMMENT '写入时间',
  PRIMARY KEY (`sno`),
  KEY `idx_students_group` (`group_label`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生群体划分结果';

-- ---------------------------------------------------------------------
-- 场景2：房屋价格预测（预测结果）
--   house_id=房屋编号(主键)  X2..X6=房屋参数  predicted_price=预测单价
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `houses` (
  `house_id`              INT      NOT NULL COMMENT '房屋编号(主键)',
  `x2_house_age`          DOUBLE   NULL     COMMENT 'X2 房龄',
  `x3_distance_mrt`       DOUBLE   NULL     COMMENT 'X3 距最近地铁站距离(米)',
  `x4_convenience_stores` INT      NULL     COMMENT 'X4 周边便利店数量',
  `x5_latitude`           DOUBLE   NULL     COMMENT 'X5 纬度',
  `x6_longitude`          DOUBLE   NULL     COMMENT 'X6 经度',
  `predicted_price`       DOUBLE   NULL     COMMENT '预测单位面积价格',
  `created_at`            TIMESTAMP NULL    DEFAULT CURRENT_TIMESTAMP COMMENT '写入时间',
  PRIMARY KEY (`house_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='房屋价格预测结果';

-- ---------------------------------------------------------------------
-- 场景3：癌症复发研判（分类结果）—— 真实列名待附件5/6(TXT)上传后补全
-- 占位示意（实际字段以真实体检指标为准）：
-- CREATE TABLE IF NOT EXISTS `cancer_cases` (
--   `case_id`        VARCHAR(32) NOT NULL COMMENT '病例编号(主键)',
--   ...（体检指标列）...
--   `recurrence`     TINYINT     NULL     COMMENT '复发研判 0=否 1=是',
--   `recur_proba`    DOUBLE      NULL     COMMENT '复发概率',
--   `created_at`     TIMESTAMP   NULL     DEFAULT CURRENT_TIMESTAMP,
--   PRIMARY KEY (`case_id`)
-- ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='癌症复发研判结果';
