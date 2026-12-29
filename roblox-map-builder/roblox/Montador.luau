--!nonstrict
-- Monta en Roblox un mapa hecho con la skill roblox-map-builder.
-- Se ejecuta una vez en modo Edit (el mapa queda guardado en el sitio) o al arrancar el servidor.
--
-- Montador.montar(require(Mapa), { kit = carpetaConLasMallas, texturas = { sillar = { color = "rbxassetid://", normal = "", rugosidad = "", metal = "" } }?, padre = workspace?, origen = CFrame?, luz = true? })
-- Sin texturas subidas usa los materiales de Roblox más parecidos, así se puede probar sin subir nada más que el kit.
local Lighting = game:GetService("Lighting")

local Montador = {}
local V3, CF, C3 = Vector3.new, CFrame.new, Color3.new
local M = Enum.Material
local SUPLENTE = {
	sillar = { M.Limestone, C3(0.88, 0.82, 0.70) }, losa = { M.Pavement, C3(0.74, 0.64, 0.54) }, marmol = { M.Marble, C3(0.90, 0.87, 0.82) }, roca = { M.Rock, C3(0.50, 0.48, 0.46) }, teja = { M.ClayRoofTiles, C3(0.60, 0.31, 0.23) },
	oro = { M.Metal, C3(0.88, 0.62, 0.24) }, madera = { M.WoodPlanks, C3(0.48, 0.34, 0.22) }, tierra = { M.Ground, C3(0.42, 0.33, 0.25) }, hierba = { M.Grass, C3(0.36, 0.50, 0.22) }, arena = { M.Sand, C3(0.86, 0.74, 0.54) }, nieve = { M.Snow, C3(0.92, 0.95, 0.98) },
	corteza = { M.Wood, C3(0.28, 0.21, 0.16) }, ladrillo = { M.Brick, C3(0.58, 0.31, 0.23) }, enlucido = { M.Plaster, C3(0.88, 0.82, 0.73) }, hierro = { M.CorrodedMetal, C3(0.28, 0.28, 0.30) }, lava = { M.CrackedLava, C3(1, 0.42, 0.16) }, cristal = { M.Glass, C3(0.62, 0.84, 0.92) },
	musgo = { M.LeafyGrass, C3(0.40, 0.50, 0.24) }, hormigon = { M.Concrete, C3(0.68, 0.67, 0.65) }, asfalto = { M.Asphalt, C3(0.28, 0.28, 0.30) }, baldosa = { M.CeramicTiles, C3(0.80, 0.86, 0.88) }, adoquin = { M.Cobblestone, C3(0.55, 0.53, 0.49) }, hielo = { M.Ice, C3(0.76, 0.90, 0.96) }, mosaico = { M.CeramicTiles, C3(0.24, 0.55, 0.58) }, bambu = { M.WoodPlanks, C3(0.72, 0.64, 0.38) },
	hojas = { M.LeafyGrass, C3(0.92, 0.56, 0.66) }, hueco = { M.SmoothPlastic, C3(0.10, 0.10, 0.11) }, lampara = { M.Neon, C3(1, 0.72, 0.40) }, tela = { M.Fabric, C3(0.66, 0.12, 0.15) }, matojo = { M.Grass, C3(0.34, 0.46, 0.20) }, agua = { M.Glass, C3(0.20, 0.50, 0.55) }, cascada = { M.Glass, C3(0.90, 0.95, 0.98) }, bruma = { M.SmoothPlastic, C3(1, 1, 1) },
}
local DOS_CARAS = { hojas = true, matojo = true, tela = true, cascada = true }

local function color(c) return C3(c[1], c[2], c[3]) end

-- Una plantilla por malla, ya con su material: clonar comparte memoria y dibujado.
local function plantilla(parte, op, noHay)
	local nombre, tex = parte[1], parte[2]
	local p = op.kit:FindFirstChild(nombre, true)
	if p and not p:IsA("BasePart") then p = p:FindFirstChildWhichIsA("BasePart", true) end
	if not p then table.insert(noHay, nombre); return nil end
	p = p:Clone()
	for _, h in p:GetChildren() do h:Destroy() end
	p.Name = nombre
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, true
	local s = SUPLENTE[tex] or SUPLENTE.sillar
	p.Material, p.Color = s[1], s[2]
	local ids = op.texturas and op.texturas[tex]
	if ids and p:IsA("MeshPart") then
		p.Color, p.Material = C3(1, 1, 1), M.SmoothPlastic
		local a = Instance.new("SurfaceAppearance")
		for clave, prop in { color = "ColorMap", normal = "NormalMap", rugosidad = "RoughnessMap", metal = "MetalnessMap" } do
			if ids[clave] and ids[clave] ~= "" then a[prop] = ids[clave] end
		end
		if tex == "hojas" then a.AlphaMode = Enum.AlphaMode.Transparency end
		a.Parent = p
	end
	if tex == "cascada" then p.Transparency = 0.35 elseif tex == "bruma" then p.Transparency = 0.8 end
	if tex == "cristal" and not ids then p.Transparency = 0.15 end
	if DOS_CARAS[tex] and p:IsA("MeshPart") then p.DoubleSided = true end
	if tex == "hojas" or tex == "matojo" or tex == "bruma" or tex == "cascada" then p.CanQuery = false end
	if tex == "bruma" or tex == "matojo" then p.CastShadow = false end
	return p
end

-- Busca la hora y la latitud que ponen el sol de Roblox donde estaba en Blender.
function Montador.orientarSol(d)
	local meta, mejor, h0, l0 = V3(d[1], d[2], d[3]).Unit, -2, 12, 0
	for paso = 1, 2 do
		local hc, lc = h0, l0
		for i = -12, 12 do
			for j = -10, 10 do
				local h = paso == 1 and 12 + i * 0.5 or hc + i * 0.04
				local l = paso == 1 and j * 9 or lc + j * 0.9
				Lighting.ClockTime, Lighting.GeographicLatitude = h, l
				local q = Lighting:GetSunDirection():Dot(meta)
				if q > mejor then mejor, h0, l0 = q, h, l end
			end
		end
	end
	Lighting.ClockTime, Lighting.GeographicLatitude = h0, l0
	return mejor
end

function Montador.iluminar(D)
	local L = D.luz
	Lighting.Brightness = math.clamp(L.fuerzaSol * 0.55, 0.6, 3)
	Lighting.ColorShift_Top = color(L.colorSol):Lerp(C3(0, 0, 0), 0.75)
	Lighting.OutdoorAmbient = color(L.cielo):Lerp(C3(0.45, 0.45, 0.48), 0.55)
	Lighting.Ambient = Lighting.OutdoorAmbient:Lerp(C3(0, 0, 0), 0.4)
	Lighting.EnvironmentDiffuseScale, Lighting.EnvironmentSpecularScale = 0.7, 1
	Lighting.ExposureCompensation, Lighting.ShadowSoftness = L.exposicion, 0.15
	local function pon(clase, props)
		local o = Lighting:FindFirstChildOfClass(clase) or Instance.new(clase)
		for k, v in props do o[k] = v end
		o.Parent = Lighting
	end
	pon("Atmosphere", { Density = math.clamp(L.densidad * 330, 0.18, 0.5), Offset = 0.1, Color = color(L.niebla), Decay = color(L.horizonte):Lerp(color(L.cielo), 0.35), Glare = 0.2, Haze = 1.4 })
	pon("BloomEffect", { Intensity = 0.45, Size = 26, Threshold = 1.3 })
	pon("ColorCorrectionEffect", { Contrast = 0.10, Saturation = 0.12, TintColor = C3(1, 1, 1):Lerp(color(L.colorSol), 0.18) })
	pon("SunRaysEffect", { Intensity = 0.06, Spread = 0.7 })
	if L.noche then Lighting.ClockTime = 0 else Montador.orientarSol(L.sol) end
end

function Montador.montar(D, op)
	assert(op and op.kit, "Falta op.kit: la carpeta o modelo con las mallas de kit.glb")
	local O = op.origen or CF()
	local raiz = Instance.new("Model")
	raiz.Name = "Mapa_" .. D.nombre
	local noHay, listas, partes, choques = {}, {}, 0, 0
	for nombre, q in D.piezas do
		local l = {}
		for _, pt in q.partes do
			local p = plantilla(pt, op, noHay)
			-- El importador cambia la escala: el tamaño bueno es el de Blender, que va en los datos.
			if p then p.Size = V3(pt[6], pt[7], pt[8]); table.insert(l, { p, V3(pt[3], pt[4], pt[5]) }) end
		end
		listas[nombre] = l
	end
	if #noHay > 0 then error("Faltan mallas en el kit: " .. table.concat(noHay, ", ", 1, math.min(8, #noHay)) .. " (" .. #noHay .. " en total)") end
	-- Por sectores: así StreamingEnabled carga por zonas y no pieza a pieza.
	local sectores = {}
	local function sector(p)
		local k = math.floor(p.X / 128) .. "_" .. math.floor(p.Z / 128)
		if not sectores[k] then
			local m = Instance.new("Model")
			m.Name = "Sector_" .. k
			pcall(function() m.LevelOfDetail = Enum.ModelLevelOfDetail.SLIM end)
			m.Parent = raiz
			sectores[k] = m
		end
		return sectores[k]
	end
	for i, c in D.colocadas do
		local q, e = D.piezas[c[1]], c[6]
		local f = O * CF(c[2], c[3], c[4]) * CFrame.Angles(0, math.rad(c[5]), 0)
		local s = sector(f.Position)
		for _, l in listas[c[1]] do
			local p = l[1]:Clone()
			if e ~= 1 then p.Size *= e end
			p.CFrame = f * CF(l[2] * e)
			p.CanCollide = q.precisa
			if q.detalle > 0 then p:SetAttribute("Nivel", q.detalle); p:AddTag("Detalle") end
			p.Parent = s
			partes += 1
		end
		if not q.precisa then
			for _, b in q.choque do
				local x = Instance.new("Part")
				x.Name, x.Anchored, x.Transparency, x.CanTouch, x.CastShadow, x.CanQuery = "Choque", true, 1, false, false, false
				x.Size = V3(math.max(0.2, b[4] * e), math.max(0.2, b[5] * e), math.max(0.2, b[6] * e))
				x.CFrame = f * CF(b[1] * e, b[2] * e, b[3] * e) * CFrame.Angles(0, math.rad(b[7]), 0)
				x.Parent = s
				choques += 1
			end
		end
		if c[1] == "farol" then
			local a = Instance.new("Part")
			a.Name, a.Anchored, a.CanCollide, a.CanQuery, a.CanTouch, a.Transparency, a.Size, a.CFrame = "LuzFarol", true, false, false, false, 1, V3(0.2, 0.2, 0.2), f * CF(0, 6.6 * e, 0)
			local l = Instance.new("PointLight")
			l.Color, l.Range, l.Brightness, l.Shadows, l.Parent = C3(1, 0.76, 0.48), 22, D.luz.noche and 2.2 or 0.7, false, a
			a.Parent = s
		end
		if i % 150 == 0 then task.wait() end
	end
	for _, b in D.bancos or {} do -- niebla baja: pocas partículas, grandes y lentas
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.Transparency, p.Size, p.CFrame = "Banco", true, false, false, false, 1, V3(b[4], b[4] * 0.12, b[4] * 0.6), O * CF(b[1], b[2], b[3])
		local e = Instance.new("ParticleEmitter")
		e.Texture = "rbxasset://textures/particles/smoke_main.dds"
		e.Color, e.LightInfluence, e.LightEmission = ColorSequence.new(color(D.luz.niebla)), 0.6, 0.1
		e.Size, e.Transparency = NumberSequence.new(b[4] * 0.35, b[4] * 0.5), NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.4, 0.82), NumberSequenceKeypoint.new(1, 1) })
		e.Lifetime, e.Rate, e.Speed, e.Rotation, e.RotSpeed = NumberRange.new(12, 18), 0.4, NumberRange.new(0.4, 1.4), NumberRange.new(0, 360), NumberRange.new(-3, 3)
		e.EmissionDirection, e.Parent = Enum.NormalId.Right, p
		p:SetAttribute("Nivel", 2)
		p:AddTag("Detalle")
		p.Parent = sector(p.CFrame.Position)
	end
	local ini = Instance.new("SpawnLocation")
	ini.Name, ini.Anchored, ini.Transparency, ini.CanCollide, ini.Size, ini.CFrame, ini.Duration = "Inicio", true, 1, false, V3(8, 1, 8), O * CF(D.inicio[1], D.inicio[2] + 0.6, D.inicio[3]), 0
	ini.Parent = raiz
	if D.agua then
		if D.agua.lava then
			local l = Instance.new("Part")
			l.Name, l.Anchored, l.Material, l.Color, l.Size, l.CFrame, l.Parent = "Lava", true, M.CrackedLava, C3(1, 0.35, 0.1), V3(1000, 4, 1000), O * CF(0, D.agua.nivel - 2, 0), raiz
		else
			local t = workspace.Terrain
			t.WaterColor, t.WaterTransparency, t.WaterReflectance, t.WaterWaveSize, t.WaterWaveSpeed = color(D.agua.color), 0.35, 0.6, 0.18, 9
			t:FillBlock(O * CF(0, D.agua.nivel - 8, 0), V3(1000, 16, 1000), M.Water)
		end
	end
	raiz.Parent = op.padre or workspace
	if op.luz ~= false then Montador.iluminar(D) end
	return raiz, { partes = partes, choques = choques, sectores = #raiz:GetChildren() - 1 }
end

return Montador
