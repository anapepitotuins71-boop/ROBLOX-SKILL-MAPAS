-- lune run probar.luau DIR   (DIR contiene Mapa.luau)  Monta el mapa entero sin Studio con las clases reales de Roblox.
local fs, luau, process, roblox = require("@lune/fs"), require("@lune/luau"), require("@lune/process"), require("@lune/roblox")
local dir = process.args[1] or error("Falta la carpeta exportada")
local aqui = debug.info(1, "s"):gsub('^%[string "', ""):gsub('"%]$', ""):gsub("[^/]*$", "")
local game = roblox.Instance.new("DataModel")
local V3, CF = roblox.Vector3, roblox.CFrame
local Lighting = game:GetService("Lighting")
local relleno
roblox.implementMethod("Lighting", "GetSunDirection", function(l) return (CF.Angles(0, math.rad(l.GeographicLatitude), 0) * CF.Angles(0, 0, math.rad((l.ClockTime - 6) * 15))).RightVector end)
roblox.implementMethod("Terrain", "FillBlock", function(_, _, t) relleno = t end)
local workspace = game:GetService("Workspace")
if not workspace:FindFirstChildOfClass("Terrain") then local t = roblox.Instance.new("Terrain"); t.Parent = workspace end
local ent = { game = game, workspace = setmetatable({ Terrain = workspace:FindFirstChildOfClass("Terrain") }, { __index = workspace }), task = { wait = function() end } }
for _, k in { "Instance", "Vector3", "CFrame", "Color3", "Enum", "ColorSequence", "NumberSequence", "NumberSequenceKeypoint", "NumberRange" } do ent[k] = roblox[k] end
local function carga(r) return luau.load(fs.readFile(r), { debugName = r, environment = ent })() end
local Montador, D = carga(aqui .. "../roblox/Montador.luau"), carga(dir .. "/Mapa.luau")
local kit = roblox.Instance.new("Folder")
local peor = 0
for _, q in D.piezas do for _, p in q.partes do
	peor = math.max(peor, p[9])
	assert(p[9] <= 20000, p[1] .. " pasa de 20.000 triángulos")
	assert(math.max(p[6], p[7], p[8]) <= 2048, p[1] .. " mide más de 2048 studs")
	local m = roblox.Instance.new("MeshPart"); m.Name = p[1]; m.Size = V3.new(1, 1, 1); m.Parent = kit
end end
local ids = {}
for _, t in D.texturas do ids[t] = { color = "rbxassetid://1", normal = "rbxassetid://2", rugosidad = "rbxassetid://3" } end
for _, conTexturas in { false, true } do
	local raiz, n = Montador.montar(D, { kit = kit, padre = workspace, texturas = conTexturas and ids or nil })
	local tri, por = 0, {}
	for _, q in D.piezas do for _, p in q.partes do por[p[1]] = p[9] end end
	for _, d in raiz:GetDescendants() do if d:IsA("BasePart") then assert(d.Anchored, d.Name .. " sin anclar"); tri += por[d.Name] or 0 end end
	print(string.format("%s: %d piezas visibles, %d cajas de choque, %d sectores, %d triángulos, malla mayor %d", conTexturas and "Con texturas" or "Sin texturas", n.partes, n.choques, n.sectores, tri, peor))
	raiz:Destroy()
end
kit:FindFirstChildWhichIsA("MeshPart"):Destroy()
local ok, e = pcall(Montador.montar, D, { kit = kit, padre = workspace })
assert(not ok and tostring(e):find("Faltan mallas"), "debe avisar si falta una malla")
assert(not D.agua or D.agua.lava or relleno, "no rellena el agua")
print("BIEN", D.nombre)
