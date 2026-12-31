local MOD_NAME = modname

PrefabFiles = { "xingchen", "xingchen_star_staff" }

TUNING.XINGCHEN_HEALTH = 200
TUNING.XINGCHEN_HUNGER = 150
TUNING.XINGCHEN_SANITY = 200
TUNING.XINGCHEN_STAR_MAX = 100
TUNING.XINGCHEN_STAR_START = 50
TUNING.XINGCHEN_STAR_REGEN = GetModConfigData("star_energy_regen") or 1

AddModCharacter("xingchen", "FEMALE")

local SKILL_COOLDOWNS = {
    guard = 15,
    starfall = 8,
    resonance = 20,
}

local function IsValidPlayer(player)
    return player ~= nil
        and player:IsValid()
        and player.components ~= nil
        and player.components.health ~= nil
        and not player.components.health:IsDead()
end

local function RemoveGuard(inst)
    if inst.components ~= nil and inst.components.health ~= nil
        and inst.components.health.externalabsorbmodifiers ~= nil then
        inst.components.health.externalabsorbmodifiers:RemoveModifier(inst, "xingchen_guard")
    end
    inst._xingchen_guard_task = nil
end

AddModRPCHandler(MOD_NAME, "cast_skill", function(player, skill)
    if not IsValidPlayer(player) or player.prefab ~= "xingchen" then
        return
    end
    local cooldown = SKILL_COOLDOWNS[skill]
    if cooldown == nil then
        return
    end

    local now = GetTime()
    player._xingchen_skill_cooldowns = player._xingchen_skill_cooldowns or {}
    if (player._xingchen_skill_cooldowns[skill] or 0) > now then
        return
    end

    local energy = player.components.xingchen_energy
    if energy == nil then
        return
    end

    if skill == "guard" then
        if player.components.health.externalabsorbmodifiers == nil or not energy:Spend(20) then
            return
        end
        player._xingchen_skill_cooldowns.guard = now + cooldown
        if player._xingchen_guard_task ~= nil then
            player._xingchen_guard_task:Cancel()
        end
        player.components.health.externalabsorbmodifiers:SetModifier(player, 0.35, "xingchen_guard")
        player._xingchen_guard_task = player:DoTaskInTime(8, RemoveGuard)

    elseif skill == "starfall" then
        if not energy:Spend(30) then
            return
        end
        player._xingchen_skill_cooldowns.starfall = now + cooldown
        local x, y, z = player.Transform:GetWorldPosition()
        local targets = TheSim:FindEntities(x, y, z, 6, { "_combat" }, { "player", "companion", "wall", "INLIMBO" })
        for _, target in ipairs(targets) do
            if target:IsValid() and target ~= player
                and target.components ~= nil
                and target.components.combat ~= nil
                and target.components.health ~= nil
                and not target.components.health:IsDead()
                and target.components.combat:CanBeAttacked() then
                target.components.combat:GetAttacked(player, 45)
            end
        end

    elseif skill == "resonance" then
        if player.components.sanity == nil or not energy:Spend(40) then
            return
        end
        player._xingchen_skill_cooldowns.resonance = now + cooldown
        player.components.health:DoDelta(50, false, "xingchen_resonance")
        player.components.sanity:DoDelta(40)
        energy:DoDelta(10)
    end
end)

local function CastFromClient(skill)
    if ThePlayer ~= nil and ThePlayer:IsValid() and ThePlayer.prefab == "xingchen" then
        SendModRPCToServer(MOD_RPC[MOD_NAME].cast_skill, skill)
    end
end

if TheInput ~= nil and TheNet ~= nil and not TheNet:IsDedicated() then
    TheInput:AddKeyDownHandler(KEY_Z, function() CastFromClient("guard") end)
    TheInput:AddKeyDownHandler(KEY_X, function() CastFromClient("starfall") end)
    TheInput:AddKeyDownHandler(KEY_C, function() CastFromClient("resonance") end)
end

STRINGS.CHARACTER_TITLES.xingchen = "星界守望者"
STRINGS.CHARACTER_NAMES.xingchen = "星辰"
STRINGS.CHARACTER_DESCRIPTIONS.xingchen = "*以星辉守护同伴\n*掌控星陨之力\n*月光下恢复更快"
STRINGS.CHARACTER_QUOTES.xingchen = "\"群星皆有回应。\""
STRINGS.CHARACTER_SURVIVABILITY.xingchen = "神秘"
STRINGS.CHARACTER_ABOUTME.xingchen = "来自星界的守望者。"

-- 星辰专属武器：星陨法杖
AddRecipe2("xingchen_star_staff", {
    Ingredient("goldnugget", 3),
    Ingredient("nightmarefuel", 2),
    Ingredient("moonrocknugget", 2),
}, TECH.MAGIC_TWO, {
    product = "xingchen_star_staff",
    description = "以星辉凝成的守望者法杖。",
}, { "MAGIC", "WEAPONS" })

STRINGS.NAMES.XINGCHEN_STAR_STAFF = "星陨法杖"
STRINGS.RECIPE_DESC.XINGCHEN_STAR_STAFF = "凝聚星辉，回应群星。"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_STAR_STAFF = "仿佛有星光在其中流动。"
STRINGS.CHARACTERS.WILSON.DESCRIBE.XINGCHEN_STAR_STAFF = "这根法杖似乎蕴藏着奇异的力量。"
