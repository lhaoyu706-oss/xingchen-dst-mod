name = "星辰：星界守望者"
description = "神明主题角色原型：以星辉驱动护佑、星陨与星界共鸣。"
author = "星辰模组项目"
version = "1.1.0"
api_version = 10
all_clients_require_mod = true
client_only_mod = false
server_only_mod = false
configuration_options = {
    { name = "star_energy_regen", label = "星辉恢复速度",
      options = {{description = "慢", data = 0.5}, {description = "标准", data = 1}, {description = "快", data = 1.5}},
      default = 1 },
}
