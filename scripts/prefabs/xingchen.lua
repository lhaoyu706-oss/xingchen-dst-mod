local assets = {
    Asset("SCRIPT", "scripts/prefabs/player_common.lua"),
}

local function common_postinit(inst)
    inst.MiniMapEntity:SetIcon("wilson.png")
    inst:AddTag("xingchen")
end

local function master_postinit(inst)
    inst.components.health:SetMaxHealth(TUNING.XINGCHEN_HEALTH or 200)
    inst.components.hunger:SetMax(TUNING.XINGCHEN_HUNGER or 150)
    inst.components.sanity:SetMax(TUNING.XINGCHEN_SANITY or 200)

    inst:AddComponent("xingchen_energy")
    inst.components.xingchen_energy:SetMax(TUNING.XINGCHEN_STAR_MAX or 100)
    inst.components.xingchen_energy:SetCurrent(TUNING.XINGCHEN_STAR_START or 50)

    inst:DoPeriodicTask(10, function(player)
        if not player:IsValid() or player.components.health:IsDead() then return end
        local multiplier = TUNING.XINGCHEN_STAR_REGEN or 1
        local amount = TheWorld.state.isday and 1 or 2
        if TheWorld.state.isfullmoon then amount = amount + 1 end
        player.components.xingchen_energy:DoDelta(amount * multiplier)
    end)
end

return MakePlayerCharacter("xingchen", "wilson", assets, common_postinit, master_postinit)
