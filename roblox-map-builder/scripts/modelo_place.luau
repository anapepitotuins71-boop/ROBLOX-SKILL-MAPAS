-- lune run modelo_place.luau DIR : crea DIR/modelo.rbxl y prueba el montaje y el movimiento sin abrir Studio.
local fs, process, roblox, luau = require("@lune/fs"), require("@lune/process"), require("@lune/roblox"), require("@lune/luau")
local aqui = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
if aqui == "" then aqui = "./" end
local codigo = aqui .. "../roblox/"
local dir = assert(process.args[1], "uso: lune run modelo_place.luau DIR")
local datos = dir .. "/roblox/"
local I, V3, C3, CF, Enum = roblox.Instance, roblox.Vector3, roblox.Color3, roblox.CFrame, roblox.Enum
local game = I.new("DataModel")

local function nuevo(clase, nombre, padre, props)
	local x = I.new(clase)
	x.Name = nombre
	for k, v in props or {} do x[k] = v end
	x.Parent = padre
	return x
end

local ws = game:GetService("Workspace")
local casa = nuevo("Folder", "Modelo", game:GetService("ServerStorage"))
for _, f in fs.readDir(datos) do
	nuevo("ModuleScript", (f:gsub("%.luau$", "")), casa, { Source = fs.readFile(datos .. f) })
end
local montar, animar = fs.readFile(codigo .. "ModeloMontar.server.luau"), fs.readFile(codigo .. "ModeloAnimar.client.luau")
nuevo("Script", "Montar", game:GetService("ServerScriptService"), { Source = montar })
local sp = game:GetService("StarterPlayer")
nuevo("LocalScript", "Animar", nuevo("StarterPlayerScripts", "StarterPlayerScripts", sp), { Source = animar })

nuevo("Part", "Suelo", ws, { Size = V3.new(200, 1, 200), CFrame = CF.new(0, -0.5, 0), Anchored = true, Color = C3.fromRGB(92, 100, 112), Material = Enum.Material.Concrete })
nuevo("SpawnLocation", "Salida", ws, { Size = V3.new(6, 1, 6), CFrame = CF.new(0, 0, 16), Anchored = true, Transparency = 1, CanCollide = false, Duration = 0 })
local luz = game:GetService("Lighting")
luz.ClockTime, luz.Brightness, luz.GlobalShadows, luz.Technology = 14.5, 2.5, true, Enum.Technology.Future
luz.OutdoorAmbient = C3.fromRGB(120, 130, 150)

local salida = dir .. "/modelo.rbxl"
fs.writeFile(salida, roblox.serializePlace(game, false))

-- ---------- prueba con mallas simuladas ----------
local Plano = luau.load(fs.readFile(datos .. "Plano.luau"))()
local mallas = 0
local AS = {}
function AS:CreateEditableMesh()
	local em = { v = 0, c = 0 }
	function em:AddVertex() self.v += 1 return self.v end
	function em:AddColor() self.c += 1 return self.c end
	function em:AddTriangle(a, b, c) assert(a and b and c, "triángulo con un vértice que no existe") return 1 end
	function em:SetFaceColors(_, t) assert(t[1] and t[2] and t[3], "color que falta") end
	function em:Destroy() end
	return em
end
function AS:CreateDataModelContentAsync() return "ok", {} end
function AS:CreateMeshPartAsync() mallas += 1 return I.new("MeshPart") end

local almacen = { WaitForChild = function() return { WaitForChild = function(_, n) return casa:FindFirstChild(n) end, GetChildren = function() return casa:GetChildren() end } end }
local paso
local falso = { GetService = function(_, n)
	if n == "AssetService" then return AS end
	if n == "ServerStorage" then return almacen end
	if n == "RunService" then return { RenderStepped = { Connect = function(_, f) paso = f end } } end
	return game:GetService(n)
end }
local entorno = {
	game = falso, workspace = ws, Content = { fromObject = function() return {} end }, task = { wait = function() end }, warn = print,
	Enum = setmetatable({ CreateContentResult = { Success = "ok" } }, { __index = function(_, k) return Enum[k] end }),
	require = function(m) return luau.load(m.Source, { debugName = m.Name })() end,
}
for _, k in { "Instance", "Vector3", "CFrame", "Color3" } do entorno[k] = roblox[k] end
luau.load(montar, { debugName = "Montar", environment = entorno })()

local modelo = ws:FindFirstChild("Modelo")
assert(modelo:GetAttribute("Fallos") == 0, "hay mallas que fallan")
assert(mallas == Plano.mallas, `se esperaban {Plano.mallas} mallas y salieron {mallas}`)

entorno.workspace = { WaitForChild = function() return modelo end }
luau.load(animar, { debugName = "Animar", environment = entorno })()
local antes = {}
for _, d in modelo:GetDescendants() do
	if d:IsA("MeshPart") then antes[d] = d.CFrame end
end
paso(0.07)
local movidas = 0
for d, cf in antes do
	if (d.CFrame.Position - cf.Position).Magnitude > 1e-4 or (d.CFrame.LookVector - cf.LookVector).Magnitude > 1e-4 or (d.CFrame.UpVector - cf.UpVector).Magnitude > 1e-4 then movidas += 1 end
end
local seMueve = Plano.todo ~= nil
for _, p in Plano.partes do seMueve = seMueve or p.mov ~= nil end
assert(not seMueve or movidas > 0, "el modelo debería moverse y no se mueve")
print(`{mallas} mallas, {movidas} en movimiento · BIEN`)
print(`PLACE {salida}`)
