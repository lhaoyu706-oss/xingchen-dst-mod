local assets = {
    Asset("ANIM", "anim/armor_wood.zip"),
}

-- Shared functional prototype for the five additional Xingchen outfits.
-- Custom outfit art/builds will replace this temporary vanilla visual.
local OUTFITS = {
    { prefab = "xingchen_pink_outfit", condition = 420, absorb = 0.65 },
    { prefab = "xingchen_blue_outfit", condition = 480, absorb = 0.70 },
    { prefab = "xingchen_maid_outfit", condition = 450, absorb = 0.65 },
    { prefab = "xingchen_nun_outfit", condition = 540, absorb = 0.75 },
    { prefab = "xingchen_swim_outfit", condition = 360, absorb = 0.60 },
}

local function MakeOutfit(data)
    local function onequip(inst, owner)
        owner.AnimState:OverrideSymbol("swap_body", "armor_wood", "swap_body")
    end

    local function onunequip(inst, owner)
        owner.AnimState:ClearOverrideSymbol("swap_body")
    end

    local function fn()
        local inst = CreateEntity()
        inst.entity:AddTransform()
        inst.entity:AddAnimState()
        inst.entity:AddNetwork()

        MakeInventoryPhysics(inst)
        inst.AnimState:SetBank("armor_wood")
        inst.AnimState:SetBuild("armor_wood")
        inst.AnimState:PlayAnimation("idle")
        inst:AddTag("xingchen_equipment")
        inst.entity:SetPristine()

        if not TheWorld.ismastersim then
            return inst
        end

        inst:AddComponent("inspectable")
        inst:AddComponent("inventoryitem")
        inst:AddComponent("armor")
        inst.components.armor:InitCondition(data.condition, data.absorb)
        inst:AddComponent("equippable")
        inst.components.equippable.equipslot = EQUIPSLOTS.BODY
        inst.components.equippable.restrictedtag = "xingchen"
        inst.components.equippable:SetOnEquip(onequip)
        inst.components.equippable:SetOnUnequip(onunequip)
        MakeHauntableLaunch(inst)
        return inst
    end

    return Prefab(data.prefab, fn, assets)
end

local prefabs = {}
for _, data in ipairs(OUTFITS) do
    table.insert(prefabs, MakeOutfit(data))
end

return unpack(prefabs)
