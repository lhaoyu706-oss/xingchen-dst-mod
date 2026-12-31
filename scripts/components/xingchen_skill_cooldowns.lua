local VALID_SKILLS = {
    guard = true,
    starfall = true,
    resonance = true,
}

local XingchenSkillCooldowns = Class(function(self, inst)
    self.inst = inst
    self.deadlines = {}
end)

function XingchenSkillCooldowns:IsReady(skill)
    return VALID_SKILLS[skill] == true
        and (self.deadlines[skill] or 0) <= GetTime()
end

function XingchenSkillCooldowns:Start(skill, duration)
    if VALID_SKILLS[skill] ~= true then
        return false
    end
    self.deadlines[skill] = GetTime() + math.max(0, duration or 0)
    return true
end

function XingchenSkillCooldowns:GetRemaining(skill)
    if VALID_SKILLS[skill] ~= true then
        return 0
    end
    return math.max(0, (self.deadlines[skill] or 0) - GetTime())
end

function XingchenSkillCooldowns:OnSave()
    local remaining = {}
    for skill, deadline in pairs(self.deadlines) do
        local timeleft = deadline - GetTime()
        if VALID_SKILLS[skill] == true and timeleft > 0 then
            remaining[skill] = timeleft
        end
    end
    return next(remaining) ~= nil and { remaining = remaining } or nil
end

function XingchenSkillCooldowns:OnLoad(data)
    self.deadlines = {}
    if data ~= nil and data.remaining ~= nil then
        for skill, timeleft in pairs(data.remaining) do
            if VALID_SKILLS[skill] == true
                and type(timeleft) == "number"
                and timeleft > 0 then
                self.deadlines[skill] = GetTime() + timeleft
            end
        end
    end
end

function XingchenSkillCooldowns:OnRemoveFromEntity()
    self.deadlines = {}
end

return XingchenSkillCooldowns
