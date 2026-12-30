-- Mueve el modelo en cada jugador: partes que oscilan o giran, y el conjunto que flota.
local modelo = workspace:WaitForChild("Modelo")
if not modelo:GetAttribute("Listo") then modelo:GetAttributeChangedSignal("Listo"):Wait() end

local function movimiento(o, t)
	local tipo = o:GetAttribute("Tipo")
	if not tipo then return CFrame.identity end
	local fase = t * o:GetAttribute("Hz") * math.pi * 2
	if tipo == "flota" then return CFrame.new(0, o:GetAttribute("Alto") * math.sin(fase), 0) end
	local pivote = o:GetAttribute("Pivote")
	local angulo = if tipo == "gira" then fase else math.rad(o:GetAttribute("Grados")) * math.sin(fase)
	return CFrame.new(pivote) * CFrame.fromAxisAngle(o:GetAttribute("Eje").Unit, angulo) * CFrame.new(-pivote)
end

local piezas = {}
for _, grupo in modelo:GetChildren() do
	for _, p in grupo:GetChildren() do
		table.insert(piezas, { p, grupo, p.CFrame })
	end
end

local t = 0
game:GetService("RunService").RenderStepped:Connect(function(dt)
	t += dt
	local todo = movimiento(modelo, t)
	for _, q in piezas do
		q[1].CFrame = todo * movimiento(q[2], t) * q[3]
	end
end)
