// ============================================================================
// SmartPark · Transformaciones Power Query (M) para Power BI Desktop
// Fuente: CSVs y resumen.json generados por reports/powerbi/export_history.py
// ============================================================================
// INSTRUCCIONES:
// 1. En Power BI Desktop → Transformar datos → Administrar parámetros → Nuevo parámetro:
//      Nombre: RutaDatos
//      Tipo: Texto
//      Valor actual: C:\ruta\a\reports\powerbi\data   (sin barra final)
// 2. Crea 5 consultas en blanco (Nuevo origen → Consulta en blanco), renómbralas
//    exactamente como: eventos, ocupacion, barrera, muestras y ControlETL,
//    y pega cada bloque en su Editor Avanzado.
// ============================================================================


// ----------------------------------------------------------------------------
// CONSULTA 1: eventos  (fuente: eventos.csv)
// ----------------------------------------------------------------------------
let
    Origen = Csv.Document(
        File.Contents(RutaDatos & "\eventos.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    TiposBase = Table.TransformColumnTypes(
        Encabezados,
        {
            {"thingName", type text},
            {"eventKey", type text},
            {"eventId", type text},
            {"eventType", type text},
            {"origin", type text},
            {"schemaVersion", type text},
            {"occurredAt", Int64.Type},
            {"receivedAt", Int64.Type},
            {"occurredAtUtc", type datetimezone},
            {"receivedAtUtc", type datetimezone},
            {"occurredAtLocal", type datetimezone},
            {"receivedAtLocal", type datetimezone},
            {"occurredDateLocal", type date}
        },
        "en-US"
    ),
    ConUID = Table.AddColumn(TiposBase, "EventUID", each [thingName] & "|" & [eventId], type text),
    ConBootId = Table.AddColumn(ConUID, "bootId", each Text.Start(Text.BeforeDelimiter([eventId], "-"), 8), type text),
    ConSeqNum = Table.AddColumn(
        ConBootId,
        "seqNum",
        each try Number.From(Expression.Evaluate("0x" & Text.AfterDelimiter([eventId], "-"))) otherwise null,
        Int64.Type
    ),
    // Remueve la zona preservando la hora local de Bolivia (evita corrimientos en PCs/Servicio Power BI)
    ConLocalDT = Table.AddColumn(
        ConSeqNum,
        "occurredLocalDT",
        each if [occurredAtLocal] <> null then DateTimeZone.RemoveZone([occurredAtLocal]) else null,
        type datetime
    ),
    ConHoraLocal = Table.AddColumn(
        ConLocalDT,
        "HoraLocal",
        each if [occurredLocalDT] <> null then Time.Hour([occurredLocalDT]) else null,
        Int64.Type
    ),
    ConLatencia = Table.AddColumn(
        ConHoraLocal,
        "LatenciaSeg",
        each if [receivedAt] <> null and [occurredAt] <> null then ([receivedAt] - [occurredAt]) / 1000.0 else null,
        type number
    )
in
    ConLatencia


// ----------------------------------------------------------------------------
// CONSULTA 2: ocupacion  (fuente: ocupacion.csv)
// ----------------------------------------------------------------------------
let
    Origen = Csv.Document(
        File.Contents(RutaDatos & "\ocupacion.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    TiposBase = Table.TransformColumnTypes(
        Encabezados,
        {
            {"thingName", type text},
            {"eventKey", type text},
            {"eventId", type text},
            {"eventType", type text},
            {"origin", type text},
            {"schemaVersion", type text},
            {"occurredAt", Int64.Type},
            {"receivedAt", Int64.Type},
            {"occurredAtUtc", type datetimezone},
            {"receivedAtUtc", type datetimezone},
            {"occurredAtLocal", type datetimezone},
            {"receivedAtLocal", type datetimezone},
            {"occurredDateLocal", type date},
            {"slot", Int64.Type},
            {"estado_anterior", type text},
            {"estado_actual", type text},
            {"slot_1", type text},
            {"slot_2", type text},
            {"slot_3", type text},
            {"slot_4", type text},
            {"capacidad", Int64.Type},
            {"ocupados", Int64.Type},
            {"disponibles", Int64.Type},
            {"modo", type text},
            {"distancia_cm", type number},
            {"vehiculo_detectado", type logical}
        },
        "en-US"
    ),
    ConUID = Table.AddColumn(TiposBase, "EventUID", each [thingName] & "|" & [eventId], type text),
    ConBootId = Table.AddColumn(ConUID, "bootId", each Text.Start(Text.BeforeDelimiter([eventId], "-"), 8), type text),
    ConLocalDT = Table.AddColumn(
        ConBootId,
        "occurredLocalDT",
        each if [occurredAtLocal] <> null then DateTimeZone.RemoveZone([occurredAtLocal]) else null,
        type datetime
    ),
    ConHoraLocal = Table.AddColumn(
        ConLocalDT,
        "HoraLocal",
        each if [occurredLocalDT] <> null then Time.Hour([occurredLocalDT]) else null,
        Int64.Type
    )
in
    ConHoraLocal


// ----------------------------------------------------------------------------
// CONSULTA 3: barrera  (fuente: barrera.csv)
// ----------------------------------------------------------------------------
let
    Origen = Csv.Document(
        File.Contents(RutaDatos & "\barrera.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    TiposBase = Table.TransformColumnTypes(
        Encabezados,
        {
            {"thingName", type text},
            {"eventKey", type text},
            {"eventId", type text},
            {"eventType", type text},
            {"origin", type text},
            {"schemaVersion", type text},
            {"occurredAt", Int64.Type},
            {"receivedAt", Int64.Type},
            {"occurredAtUtc", type datetimezone},
            {"receivedAtUtc", type datetimezone},
            {"occurredAtLocal", type datetimezone},
            {"receivedAtLocal", type datetimezone},
            {"occurredDateLocal", type date},
            {"anterior", type text},
            {"actual", type text},
            {"posicion_estimada", type logical}
        },
        "en-US"
    ),
    ConUID = Table.AddColumn(TiposBase, "EventUID", each [thingName] & "|" & [eventId], type text),
    ConBootId = Table.AddColumn(ConUID, "bootId", each Text.Start(Text.BeforeDelimiter([eventId], "-"), 8), type text),
    ConLocalDT = Table.AddColumn(
        ConBootId,
        "occurredLocalDT",
        each if [occurredAtLocal] <> null then DateTimeZone.RemoveZone([occurredAtLocal]) else null,
        type datetime
    ),
    ConHoraLocal = Table.AddColumn(
        ConLocalDT,
        "HoraLocal",
        each if [occurredLocalDT] <> null then Time.Hour([occurredLocalDT]) else null,
        Int64.Type
    )
in
    ConHoraLocal


// ----------------------------------------------------------------------------
// CONSULTA 4: muestras  (fuente: muestras.csv)
// ----------------------------------------------------------------------------
let
    Origen = Csv.Document(
        File.Contents(RutaDatos & "\muestras.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    TiposBase = Table.TransformColumnTypes(
        Encabezados,
        {
            {"thingName", type text},
            {"eventKey", type text},
            {"eventId", type text},
            {"eventType", type text},
            {"origin", type text},
            {"schemaVersion", type text},
            {"occurredAt", Int64.Type},
            {"receivedAt", Int64.Type},
            {"occurredAtUtc", type datetimezone},
            {"receivedAtUtc", type datetimezone},
            {"occurredAtLocal", type datetimezone},
            {"receivedAtLocal", type datetimezone},
            {"occurredDateLocal", type date},
            {"slot_1", type text},
            {"slot_2", type text},
            {"slot_3", type text},
            {"slot_4", type text},
            {"capacidad", Int64.Type},
            {"ocupados", Int64.Type},
            {"disponibles", Int64.Type},
            {"modo", type text},
            {"distancia_cm", type number},
            {"vehiculo_detectado", type logical}
        },
        "en-US"
    ),
    ConUID = Table.AddColumn(TiposBase, "EventUID", each [thingName] & "|" & [eventId], type text),
    ConBootId = Table.AddColumn(ConUID, "bootId", each Text.Start(Text.BeforeDelimiter([eventId], "-"), 8), type text),
    ConLocalDT = Table.AddColumn(
        ConBootId,
        "occurredLocalDT",
        each if [occurredAtLocal] <> null then DateTimeZone.RemoveZone([occurredAtLocal]) else null,
        type datetime
    ),
    ConHoraLocal = Table.AddColumn(
        ConLocalDT,
        "HoraLocal",
        each if [occurredLocalDT] <> null then Time.Hour([occurredLocalDT]) else null,
        Int64.Type
    )
in
    ConHoraLocal


// ----------------------------------------------------------------------------
// CONSULTA 5: ControlETL  (fuente: resumen.json · Auditoría RF18)
// ----------------------------------------------------------------------------
let
    Json = Json.Document(File.Contents(RutaDatos & "\resumen.json")),
    Rows = Json[rowsByDataset],
    Cnt = Json[counters],
    Registro = #table(
        type table [
            Fuente = text,
            ExportadoUtc = datetimezone,
            ZonaHoraria = text,
            FiltroThing = text,
            PrimerEventoUtc = datetimezone,
            UltimoEventoUtc = datetimezone,
            FilasLeidas = Int64.Type,
            FilasEventos = Int64.Type,
            FilasOcupacion = Int64.Type,
            FilasBarrera = Int64.Type,
            FilasMuestras = Int64.Type,
            Duplicados = Int64.Type,
            PruebasManuales = Int64.Type,
            Invalidos = Int64.Type,
            NoSoportados = Int64.Type,
            FueraDeRango = Int64.Type,
            SinPayload = Int64.Type,
            SinReceivedAt = Int64.Type
        ],
        {{
            Record.FieldOrDefault(Json, "source", "desconocido"),
            try DateTimeZone.FromText(Record.FieldOrDefault(Json, "exportedAtUtc", null)) otherwise null,
            Record.FieldOrDefault(Json, "timezone", "America/La_Paz"),
            Record.FieldOrDefault(Json, "thingFilter", "Todos"),
            try DateTimeZone.FromText(Record.FieldOrDefault(Json, "firstOccurredAtUtc", null)) otherwise null,
            try DateTimeZone.FromText(Record.FieldOrDefault(Json, "lastOccurredAtUtc", null)) otherwise null,
            Record.FieldOrDefault(Cnt, "read", 0),
            Record.FieldOrDefault(Rows, "eventos", 0),
            Record.FieldOrDefault(Rows, "ocupacion", 0),
            Record.FieldOrDefault(Rows, "barrera", 0),
            Record.FieldOrDefault(Rows, "muestras", 0),
            Record.FieldOrDefault(Cnt, "duplicates", 0),
            Record.FieldOrDefault(Cnt, "manual_test", 0),
            Record.FieldOrDefault(Cnt, "invalid", 0),
            Record.FieldOrDefault(Cnt, "unsupported", 0),
            Record.FieldOrDefault(Cnt, "out_of_range", 0),
            Record.FieldOrDefault(Cnt, "missing_payload", 0),
            Record.FieldOrDefault(Cnt, "missing_received_at", 0)
        }}
    )
in
    Registro
