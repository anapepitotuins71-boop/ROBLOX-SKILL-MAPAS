-- Monta el modelo en el servidor a partir de los datos hechos en Blender.
local AssetService = game:GetService("AssetService")
local casa = game:GetService("ServerStorage"):WaitForChild("Modelo")
local Plano = require(casa:WaitForChild("Plano"))
local V3, CF = Vector3.new, CFrame.new

local B64 = {}
for i = 1, 64 do B64[string.byte("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", i)] = i - 1 end
local function bytes(s)
	local fin = #s
	while string.byte(s, fin) == 61 do fin -= 1 end
	local b, j = buffer.create(fin * 3 // 4), 0
	for i = 1, fin, 4 do
		local c1, c2, c3, c4 = string.byte(s, i, i + 3)
		local v = B64[c1] * 262144 + B64[c2] * 4096 + (B64[c3] or 0) * 64 + (B64[c4] or 0)
		buffer.writeu8(b, j, v // 65536)
		if i + 2 <= fin then buffer.writeu8(b, j + 1, v // 256 % 256) end
		if i + 3 <= fin then buffer.writeu8(b, j + 2, v % 256) end
		j += 3
	end
	return b
end

local function hacer(q)
	local em = assert(AssetService:CreateEditableMesh(), "sin memoria para mallas")
	local v, t, ids, col, paleta = bytes(q.v), bytes(q.t), table.create(q.nv), table.create(q.nv), {}
	for i = 0, q.nv - 1 do
		local o = i * 9
		ids[i] = em:AddVertex(V3(
			(buffer.readu16(v, o) / 65535 - 0.5) * q.tam[1],
			(buffer.readu16(v, o + 2) / 65535 - 0.5) * q.tam[2],
			(buffer.readu16(v, o + 4) / 65535 - 0.5) * q.tam[3]))
		local r, g, b = buffer.readu8(v, o + 6) // 4, buffer.readu8(v, o + 7) // 4, buffer.readu8(v, o + 8) // 4
		local k = r * 4096 + g * 64 + b
		if not paleta[k] then paleta[k] = em:AddColor(Color3.new(r / 63, g / 63, b / 63), 1) end
		col[i] = paleta[k]
	end
	for i = 0, q.nt - 1 do
		local a, b, c = buffer.readu16(t, i * 6), buffer.readu16(t, i * 6 + 2), buffer.readu16(t, i * 6 + 4)
		local f = em:AddTriangle(ids[a], ids[b], ids[c])
		em:SetFaceColors(f, { col[a], col[b], col[c] })
	end
	local r, contenido = AssetService:CreateDataModelContentAsync(Content.fromObject(em))
	if r ~= Enum.CreateContentResult.Success then em:Destroy(); error("malla sin sitio: " .. tostring(r)) end
	local p = AssetService:CreateMeshPartAsync(contenido, { CollisionFidelity = Enum.CollisionFidelity.Box })
	em:Destroy()
	p.Name, p.Anchored, p.CanCollide, p.CanTouch = q.k, true, false, false
	p.Color, p.Material, p.Reflectance = Color3.new(1, 1, 1), Enum.Material[q.mat], q.brillo
	return p, V3(q.lo[1] + q.tam[1] / 2, q.lo[2] + q.tam[2] / 2, q.lo[3] + q.tam[3] / 2)
end

local origen = V3(0, Plano.altura, 0)
local modelo = Instance.new("Folder")
modelo.Name = "Modelo"

local function marca(objeto, mov, prefijo)
	if not mov then return end
	objeto:SetAttribute(prefijo .. "Tipo", mov.tipo)
	objeto:SetAttribute(prefijo .. "Hz", mov.hz)
	if mov.grados then objeto:SetAttribute(prefijo .. "Grados", mov.grados) end
	if mov.alto then objeto:SetAttribute(prefijo .. "Alto", mov.alto) end
	if mov.eje then objeto:SetAttribute(prefijo .. "Eje", V3(mov.eje[1], mov.eje[2], mov.eje[3])) end
	local p = mov.pivote or { 0, 0, 0 }
	objeto:SetAttribute(prefijo .. "Pivote", origen + V3(p[1], p[2], p[3]))
end

local hechas, fallos = {}, 0
for _, m in casa:GetChildren() do
	if m.Name:match("^Mallas") then
		for _, q in require(m) do
			local ok, p, centro = pcall(hacer, q)
			if ok then hechas[q.k] = { p, centro } else fallos += 1; warn("[Modelo] " .. q.k .. ": " .. tostring(p)) end
			task.wait()
		end
	end
end

for nombre, parte in Plano.partes do
	local grupo = Instance.new("Folder")
	grupo.Name, grupo.Parent = nombre, modelo
	marca(grupo, parte.mov, "")
	for _, clave in parte.mallas do
		local h = hechas[clave]
		if h then
			h[1].CFrame = CF(origen + h[2])
			h[1].Parent = grupo
		end
	end
end
marca(modelo, Plano.todo, "")
modelo.Parent = workspace
modelo:SetAttribute("Fallos", fallos)
modelo:SetAttribute("Listo", true)
if fallos > 0 then warn("[Modelo] Activa Experience Settings > Security > Allow Mesh / Image APIs y vuelve a darle a Play") end
print(`[Modelo] listo: {Plano.mallas - fallos} mallas, {fallos} fallos`)
