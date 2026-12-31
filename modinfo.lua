name = "星辰：星界守望者"
description = "可游玩测试版：星辉护佑、星陨与星界共鸣；含六套服装物品原型。"
author = "星辰模组项目"
version = "1.2.0"
api_version = 10
all_clients_require_mod = true
client_only_mod = false
server_only_mod = false
configuration_options = {
    { name = "star_energy_regen", label = "星辉恢复速度",
      options = {{description = "慢", data = 0.5}, {description = "标准", data = 1}, {description = "快", data = 1.5}},
      default = 1 },
}
