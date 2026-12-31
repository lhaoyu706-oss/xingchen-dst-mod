local XingchenEnergy = Class(function(self, inst)
    self.inst = inst
    self.max = 100
    self.current = 50
end)

function XingchenEnergy:SetMax(value)
    self.max = math.max(1, value or 100)
    self.current = math.min(self.current, self.max)
end

function XingchenEnergy:SetCurrent(value)
    self.current = math.max(0, math.min(self.max, value or 0))
end

function XingchenEnergy:DoDelta(delta)
    self:SetCurrent(self.current + (delta or 0))
    return self.current
end

function XingchenEnergy:Spend(cost)
    cost = cost or 0
    if self.current < cost then return false end
    self:DoDelta(-cost)
    return true
end

return XingchenEnergy
