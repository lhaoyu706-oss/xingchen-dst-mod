local MOD_NAME = modname

PrefabFiles = { "xingchen", "xingchen_star_staff", "xingchen_celestial_robe", "xingchen_starlight_armor", "xingchen_outfits" }

TUNING.XINGCHEN_HEALTH = 200
TUNING.XINGCHEN_HUNGER = 150
TUNING.XINGCHEN_SANITY = 200
TUNING.XINGCHEN_STAR_MAX = 100
TUNING.XINGCHEN_STAR_START = 50
TUNING.XINGCHEN_STAR_REGEN = GetModConfigData("star_energy_regen") or 1


-- Character-select portraits and save-slot portrait atlases.
-- AddModCharacter resolves these prefab-named atlas paths in the front end.
Assets = Assets or {}
for _, asset in ipairs({
    { "ATLAS", "images/selectscreen_portraits/xingchen.xml" },
    { "IMAGE", "images/selectscreen_portraits/xingchen.tex" },
    { "ATLAS", "images/selectscreen_portraits/xingchen_silho.xml" },
    { "IMAGE", "images/selectscreen_portraits/xingchen_silho.tex" },
    { "ATLAS", "images/saveslot_portraits/xingchen.xml" },
    { "IMAGE", "images/saveslot_portraits/xingchen.tex" },
}) do
    table.insert(Assets, Asset(asset[1], asset[2]))
end

-- Front-end character avatar atlas.
Assets = Assets or {}
table.insert(Assets, Asset("ATLAS", "images/avatars/avatar_xingchen.xml"))
table.insert(Assets, Asset("IMAGE", "images/avatars/avatar_xingchen.tex"))
table.insert(Assets, Asset("ATLAS", "images/map_icons/xingchen.xml"))
table.insert(Assets, Asset("IMAGE", "images/map_icons/xingchen.tex"))
table.insert(Assets, Asset("ATLAS", "images/outfits/xingchen_outfits.xml"))
table.insert(Assets, Asset("IMAGE", "images/outfits/xingchen_outfits.tex"))
AddMinimapAtlas("images/map_icons/xingchen.xml")

-- Register the six first-version outfit concept images as inventory icons.
for _, image in ipairs({
    "starry_divine_armor.tex",
    "pink_sakura_princess.tex",
    "ice_blue_dream.tex",
    "star_maiden.tex",
    "star_nun.tex",
    "ocean_swimsuit.tex",
}) do
    AddInventoryItemAtlas("images/outfits/xingchen_outfits.xml", image)
end
if GLOBAL.MOD_AVATAR_LOCATIONS ~= nil then
    GLOBAL.MOD_AVATAR_LOCATIONS.xingchen = "images/avatars/"
end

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

local function ClearGuard(inst)
    -- Cancel the previous expiry when death or revival clears the shield.
    -- Otherwise an old timer could remove a newly cast shield after revival.
    if inst._xingchen_guard_task ~= nil then
        inst._xingchen_guard_task:Cancel()
        inst._xingchen_guard_task = nil
    end
    RemoveGuard(inst)
end

local function EnsureGuardCleanupListeners(player)
    if player._xingchen_guard_cleanup_listeners then
        return
    end
    player._xingchen_guard_cleanup_listeners = true
    player:ListenForEvent("death", ClearGuard)
    player:ListenForEvent("respawnfromghost", ClearGuard)
end

AddModRPCHandler(MOD_NAME, "cast_skill", function(player, skill)
    if not IsValidPlayer(player) or player.prefab ~= "xingchen" then
        return
    end
    local cooldown = SKILL_COOLDOWNS[skill]
    if cooldown == nil then
        return
    end

    local cooldowns = player.components.xingchen_skill_cooldowns
    if cooldowns == nil or not cooldowns:IsReady(skill) then
        return
    end

    local energy = player.components.xingchen_energy
    if energy == nil then
        return
    end

    if skill == "guard" then
        EnsureGuardCleanupListeners(player)
        if player.components.health.externalabsorbmodifiers == nil or not energy:Spend(20) then
            return
        end
        cooldowns:Start("guard", cooldown)
        if player._xingchen_guard_task ~= nil then
            player._xingchen_guard_task:Cancel()
        end
        player.components.health.externalabsorbmodifiers:SetModifier(player, 0.35, "xingchen_guard")
        player._xingchen_guard_task = player:DoTaskInTime(8, RemoveGuard)

    elseif skill == "starfall" then
        if not energy:Spend(30) then
            return
        end
        cooldowns:Start("starfall", cooldown)
        local x, y, z = player.Transform:GetWorldPosition()
        local targets = TheSim:FindEntities(x, y, z, 6, { "_combat" }, { "player", "companion", "wall", "INLIMBO" })
        for _, target in ipairs(targets) do
            if target:IsValid() and target ~= player
                and target.components ~= nil
                and target.components.combat ~= nil
                and target.components.health ~= nil
                and not target.components.health:IsDead()
                -- Respect the attacker's ally rules and the target's attacker-aware
                -- permission check, not just the target's generic attackable state.
                and player.components.combat ~= nil
                and not player.components.combat:IsAlly(target)
                and target.components.combat:CanBeAttacked(player) then
                target.components.combat:GetAttacked(player, 45)
            end
        end

    elseif skill == "resonance" then
        if player.components.sanity == nil or not energy:Spend(40) then
            return
        end
        cooldowns:Start("resonance", cooldown)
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


-- Character-only Starglow readout. Values are replicated net floats so this
-- display works for remote clients as well as the host.
AddClassPostConstruct("widgets/statusdisplays", function(self)
    -- statusdisplays owns the player reference; avoid relying on constructor args.
    local owner = self.owner
    if owner == nil or owner.prefab ~= "xingchen" then
        return
    end

    local function UpdateXingchenEnergy()
        local current_net = owner._xingchen_energy_net
        local max_net = owner._xingchen_energy_max_net
        if current_net ~= nil and max_net ~= nil and self.xingchen_energy_text ~= nil then
            local current = math.floor(current_net:value() + 0.5)
            local maximum = math.floor(max_net:value() + 0.5)
            self.xingchen_energy_text:SetString("星辉 " .. current .. "/" .. maximum)
        end
        local function CooldownText(netvar, key)
            local value = netvar ~= nil and math.ceil(netvar:value()) or 0
            return key .. (value > 0 and (tostring(value) .. "秒") or "就绪")
        end
        if self.xingchen_skill_text ~= nil then
            self.xingchen_skill_text:SetString(
                CooldownText(owner._xingchen_guard_cd_net, "Z ")
                .. "  " .. CooldownText(owner._xingchen_starfall_cd_net, "X ")
                .. "  " .. CooldownText(owner._xingchen_resonance_cd_net, "C ")
            )
        end
    end

    self.xingchen_energy_text = self:AddChild(Text(NUMBERFONT, 24))
    self.xingchen_energy_text:SetPosition(-105, -72, 0)
    self.xingchen_energy_text:SetColour(0.72, 0.58, 1, 1)
    self.xingchen_energy_text:SetHAlign(ANCHOR_MIDDLE)
    self.xingchen_skill_text = self:AddChild(Text(NUMBERFONT, 18))
    self.xingchen_skill_text:SetPosition(-105, -94, 0)
    self.xingchen_skill_text:SetColour(0.88, 0.84, 1, 1)
    self.xingchen_skill_text:SetHAlign(ANCHOR_MIDDLE)
    UpdateXingchenEnergy()

    -- Attach the owner event to the widget entity, matching vanilla
    -- StatusDisplays listener ownership so destroying/rebuilding the HUD
    -- also releases this callback and its closure.
    self.inst:ListenForEvent("xingchen_energy_dirty", UpdateXingchenEnergy, owner)
    self.inst:ListenForEvent("xingchen_skill_dirty", UpdateXingchenEnergy, owner)
end)


-- Xingchen equipment prototypes. Recipes use standard DST ingredients and
-- science-tier crafting so the items are obtainable in a normal survival world.
AddRecipe2("xingchen_star_staff", {
    Ingredient("goldnugget", 2),
    Ingredient("nightmarefuel", 2),
    Ingredient("twigs", 4),
}, TECH.SCIENCE_TWO)

AddRecipe2("xingchen_celestial_robe", {
    Ingredient("silk", 6),
    Ingredient("rope", 2),
    Ingredient("moonrocknugget", 2),
}, TECH.SCIENCE_TWO)


AddRecipe2("xingchen_starlight_armor", {
    Ingredient("moonrocknugget", 4),
    Ingredient("nightmarefuel", 3),
    Ingredient("purplegem", 1),
    Ingredient("silk", 4),
}, TECH.MAGIC_TWO, { builder_tag = "xingchen" })


-- Additional Xingchen outfit recipes (visuals are prototype placeholders until
-- the dedicated outfit animation builds are authored and compiled).
AddRecipe2("xingchen_pink_outfit", {
    Ingredient("silk", 6), Ingredient("petals", 4), Ingredient("rope", 1),
}, TECH.SCIENCE_TWO, { builder_tag = "xingchen" })

AddRecipe2("xingchen_blue_outfit", {
    Ingredient("silk", 6), Ingredient("ice", 4), Ingredient("rope", 1),
}, TECH.SCIENCE_TWO, { builder_tag = "xingchen" })

AddRecipe2("xingchen_maid_outfit", {
    Ingredient("silk", 6), Ingredient("cutgrass", 4), Ingredient("rope", 1),
}, TECH.SCIENCE_TWO, { builder_tag = "xingchen" })

AddRecipe2("xingchen_nun_outfit", {
    Ingredient("silk", 8), Ingredient("nightmarefuel", 2), Ingredient("rope", 2),
}, TECH.MAGIC_TWO, { builder_tag = "xingchen" })

AddRecipe2("xingchen_swim_outfit", {
    Ingredient("silk", 5), Ingredient("tentaclespots", 2), Ingredient("rope", 1),
}, TECH.SCIENCE_TWO, { builder_tag = "xingchen" })

STRINGS.NAMES.XINGCHEN_PINK_OUTFIT = "粉樱星姬装"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_PINK_OUTFIT = "轻盈的粉色星花服饰。"
STRINGS.RECIPE_DESC.XINGCHEN_PINK_OUTFIT = "以花瓣与丝线织成的清凉星姬装。"
STRINGS.NAMES.XINGCHEN_BLUE_OUTFIT = "星海幻梦装"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_BLUE_OUTFIT = "仿佛带着海风与星光。"
STRINGS.RECIPE_DESC.XINGCHEN_BLUE_OUTFIT = "冰蓝色的轻盈星海服饰。"
STRINGS.NAMES.XINGCHEN_MAID_OUTFIT = "星辰女仆装"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_MAID_OUTFIT = "整洁又俏皮的星辰女仆服。"
STRINGS.RECIPE_DESC.XINGCHEN_MAID_OUTFIT = "星辰专属的轻便女仆服。"
STRINGS.NAMES.XINGCHEN_NUN_OUTFIT = "圣夜修女装"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_NUN_OUTFIT = "端庄的黑白长袍与星形饰物。"
STRINGS.RECIPE_DESC.XINGCHEN_NUN_OUTFIT = "以星辉点缀的修女长袍。"
STRINGS.NAMES.XINGCHEN_SWIM_OUTFIT = "星海泳装"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_SWIM_OUTFIT = "适合海边与夏日的星光泳装。"
STRINGS.RECIPE_DESC.XINGCHEN_SWIM_OUTFIT = "轻便的夏日星海泳装。"

STRINGS.NAMES.XINGCHEN_STARLIGHT_ARMOR = "星穹神铠"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_STARLIGHT_ARMOR = "只有星界守望者才能驾驭其中的星辉。"
STRINGS.RECIPE_DESC.XINGCHEN_STARLIGHT_ARMOR = "星辰专属护甲，穿戴时缓慢回复星辉。"

STRINGS.NAMES.XINGCHEN_STAR_STAFF = "星辉法杖"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_STAR_STAFF = "杖尖凝聚着星辰的微光。"
STRINGS.RECIPE_DESC.XINGCHEN_STAR_STAFF = "将星辉凝成可挥舞的力量。"

STRINGS.NAMES.XINGCHEN_CELESTIAL_ROBE = "星界长袍"
STRINGS.CHARACTERS.GENERIC.DESCRIBE.XINGCHEN_CELESTIAL_ROBE = "仿佛披着一片宁静的夜空。"
STRINGS.RECIPE_DESC.XINGCHEN_CELESTIAL_ROBE = "以星岩与丝线编织的守护衣袍。"

STRINGS.CHARACTER_TITLES.xingchen = "星界守望者"
STRINGS.CHARACTER_NAMES.xingchen = "星辰"
STRINGS.CHARACTER_DESCRIPTIONS.xingchen = "*以星辉守护同伴\n*掌控星陨之力\n*月光下恢复更快"
STRINGS.CHARACTER_QUOTES.xingchen = "\"群星皆有回应。\""
STRINGS.CHARACTER_SURVIVABILITY.xingchen = "神秘"
STRINGS.CHARACTER_ABOUTME.xingchen = "来自星界的守望者。"
