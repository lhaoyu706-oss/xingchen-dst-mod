local XingchenEnergy = Class(function(self, inst)
    self.inst = inst
    self.max = 100
    self.current = 50
end)

function XingchenEnergy:_Sync()
    local inst = self.inst
    if inst._xingchen_energy_net ~= nil then
        inst._xingchen_energy_net:set(self.current)
    end
    if inst._xingchen_energy_max_net ~= nil then
        inst._xingchen_energy_max_net:set(self.max)
    end
end

function XingchenEnergy:SetMax(value)
    self.max = math.max(1, value or 100)
    self.current = math.min(self.current, self.max)
    self:_Sync()
end

function XingchenEnergy:SetCurrent(value)
    self.current = math.max(0, math.min(self.max, value or 0))
    self:_Sync()
end

function XingchenEnergy:DoDelta(delta)
    self:SetCurrent(self.current + (delta or 0))
    return self.current
end

function XingchenEnergy:Spend(cost)
    cost = math.max(0, cost or 0)
    if self.current < cost then
        return false
    end
    self:DoDelta(-cost)
    return true
end

function XingchenEnergy:GetPercent()
    return self.max > 0 and self.current / self.max or 0
end

function XingchenEnergy:OnSave()
    return {
        current = self.current,
        max = self.max,
    }
end

function XingchenEnergy:OnLoad(data)
    if data ~= nil then
        self:SetMax(data.max or 100)
        self:SetCurrent(data.current or 50)
    else
        self:_Sync()
    end
end

return XingchenEnergy
