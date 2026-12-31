local assets = {
    Asset("SCRIPT", "scripts/prefabs/player_common.lua"),
    -- Register the compiled custom build so SetBuild("xingchen") can resolve its symbols.
    -- The player continues to use the shared Wilson animation bank.
    Asset("ANIM", "anim/xingchen.zip"),
}

local function common_postinit(inst)
    -- Keep the complete Wilson player stategraph animation bank; apply Xingchen visual symbols as the build.
    -- Use the guaranteed base-game Wilson build until the custom SCML symbol map is
    -- authored against Wilson bank symbols and verified in-game. Loading a build
    -- with unrelated symbol names can make the player invisible or break equipment.
    inst.AnimState:SetBuild("wilson")
    inst.MiniMapEntity:SetIcon("xingchen.png")
    inst:AddTag("xingchen")

    -- Networked meter values are readable by client-side UI without replicating
    -- the server-only custom component itself.
    inst._xingchen_energy_net = net_float(inst.GUID, "xingchen_energy.current", "xingchen_energy_dirty")
    inst._xingchen_energy_max_net = net_float(inst.GUID, "xingchen_energy.max", "xingchen_energy_dirty")
    inst._xingchen_guard_cd_net = net_float(inst.GUID, "xingchen_skill.guard", "xingchen_skill_dirty")
    inst._xingchen_starfall_cd_net = net_float(inst.GUID, "xingchen_skill.starfall", "xingchen_skill_dirty")
    inst._xingchen_resonance_cd_net = net_float(inst.GUID, "xingchen_skill.resonance", "xingchen_skill_dirty")
    inst._xingchen_energy_net:set(50)
    inst._xingchen_energy_max_net:set(100)
    inst._xingchen_guard_cd_net:set(0)
    inst._xingchen_starfall_cd_net:set(0)
    inst._xingchen_resonance_cd_net:set(0)
end

local function UpdatePassiveBonuses(player)
    if not player:IsValid() or player.components.health == nil or player.components.health:IsDead() then
        return
    end

    local is_night = TheWorld.state.isnight or TheWorld.state.isdusk
    if player.components.locomotor ~= nil then
        player.components.locomotor:SetExternalSpeedMultiplier(
            player, "xingchen_night", is_night and 1.10 or 1
        )
    end

    if player.components.combat ~= nil
        and player.components.combat.externaldamagemultipliers ~= nil then
        if TheWorld.state.isfullmoon then
            player.components.combat.externaldamagemultipliers:SetModifier(
                player, 1.10, "xingchen_fullmoon"
            )
        else
            player.components.combat.externaldamagemultipliers:RemoveModifier(
                player, "xingchen_fullmoon"
            )
        end
    end
end

local function master_postinit(inst)
    inst.components.health:SetMaxHealth(TUNING.XINGCHEN_HEALTH or 200)
    inst.components.hunger:SetMax(TUNING.XINGCHEN_HUNGER or 150)
    inst.components.sanity:SetMax(TUNING.XINGCHEN_SANITY or 200)
    -- 星辰不受夜间黑暗带来的常规理智持续流失。
    inst.components.sanity.night_drain_mult = 0

    inst:AddComponent("xingchen_energy")
    inst.components.xingchen_energy:SetMax(TUNING.XINGCHEN_STAR_MAX or 100)
    inst.components.xingchen_energy:SetCurrent(TUNING.XINGCHEN_STAR_START or 50)

    -- Skill cooldown deadlines are saved with the character component data.
    inst:AddComponent("xingchen_skill_cooldowns")

    -- 击杀目标时获得星辉，而不是每次命中都获得。
    inst:ListenForEvent("killed", function(player, data)
        if data ~= nil and data.victim ~= nil
            and player.components.xingchen_energy ~= nil then
            player.components.xingchen_energy:DoDelta(8)
        end
    end)

    -- Refresh passive bonuses periodically and immediately after revival.
    UpdatePassiveBonuses(inst)
    inst:ListenForEvent("respawnfromghost", UpdatePassiveBonuses)
    inst:DoPeriodicTask(5, UpdatePassiveBonuses)

    -- Replicate cooldown time remaining for the client HUD. The authoritative
    -- deadlines remain in the server component and are still saved normally.
    inst:DoPeriodicTask(0.25, function(player)
        if not player:IsValid() or player.components.xingchen_skill_cooldowns == nil then
            return
        end
        local cooldowns = player.components.xingchen_skill_cooldowns
        player._xingchen_guard_cd_net:set(cooldowns:GetRemaining("guard"))
        player._xingchen_starfall_cd_net:set(cooldowns:GetRemaining("starfall"))
        player._xingchen_resonance_cd_net:set(cooldowns:GetRemaining("resonance"))
    end)

    inst:DoPeriodicTask(10, function(player)
        if not player:IsValid() or player.components.health:IsDead() then
            return
        end
        local multiplier = TUNING.XINGCHEN_STAR_REGEN or 1
        local amount = TheWorld.state.isday and 1 or 2
        if TheWorld.state.isfullmoon then
            amount = amount + 1
        end
        player.components.xingchen_energy:DoDelta(amount * multiplier)
    end)
end

return MakePlayerCharacter("xingchen", "wilson", assets, common_postinit, master_postinit)
