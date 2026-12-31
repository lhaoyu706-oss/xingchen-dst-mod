local assets = {
    Asset("ANIM", "anim/armor_wood.zip"),
    Asset("ATLAS", "images/outfits/xingchen_outfits.xml"),
}

local function onequip(inst, owner)
    owner.AnimState:OverrideSymbol("swap_body", "armor_wood", "swap_body")
    if owner.prefab == "xingchen" then
        inst._xingchen_regen_task = owner:DoPeriodicTask(10, function(player)
            if player:IsValid() and player.components ~= nil
                and player.components.xingchen_energy ~= nil
                and player.components.inventory ~= nil
                and player.components.inventory:GetEquippedItem(EQUIPSLOTS.BODY) == inst then
                player.components.xingchen_energy:DoDelta(2)
            end
        end)
    end
end

local function onunequip(inst, owner)
    owner.AnimState:ClearOverrideSymbol("swap_body")
    if inst._xingchen_regen_task ~= nil then
        inst._xingchen_regen_task:Cancel()
        inst._xingchen_regen_task = nil
    end
end

local function onremove(inst)
    if inst._xingchen_regen_task ~= nil then
        inst._xingchen_regen_task:Cancel()
        inst._xingchen_regen_task = nil
    end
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
    inst:AddTag("metal")

    inst.entity:SetPristine()
    if not TheWorld.ismastersim then
        return inst
    end

    inst:AddComponent("inspectable")
    inst:AddComponent("inventoryitem")
    inst.components.inventoryitem.imagename = "starry_divine_armor"
    inst.components.inventoryitem.atlasname = "images/outfits/xingchen_outfits.xml"

    inst:AddComponent("armor")
    inst.components.armor:InitCondition(630, 0.8)

    inst:AddComponent("equippable")
    inst.components.equippable.equipslot = EQUIPSLOTS.BODY
    inst.components.equippable.restrictedtag = "xingchen"
    inst.components.equippable:SetOnEquip(onequip)
    inst.components.equippable:SetOnUnequip(onunequip)

    inst:ListenForEvent("onremove", onremove)
    MakeHauntableLaunch(inst)
    return inst
end

return Prefab("xingchen_starlight_armor", fn, assets)
