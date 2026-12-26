# Trumore API map — endpoint → Trumore screen

Reference for the unofficial Togg/Trumore cloud API surface, compiled from
Trumore 2.0.6–2.1.29 APKs (Dart strings + blutter for `libapp.so`, native
`tva_home_widget` from jadx), the app's UI labels, and unauthenticated route
probes (26 Dec 2026). **Status** column: `used` = the integration calls it,
`alive` = route exists without auth (401/405; handler still needs a token),
`gone` = 404, `strings` = only seen in the APK, not probed.

## Smart Device ("Akıllı Cihazım") — telemetry and cards

| API | Host | Trumore screen / UI label | Returns |
|---|---|---|---|
| `GET /v/api/Vehicles` | navigation-api | Garage / vehicle picker (vehicle name, VIN, model, plate) | list; `isActive` marks the app's selected car, not availability — filter only `isDeleted` |
| `GET /info/api/v3/VehicleInfo?vin=` | tva-api | Smart Device home ("Akıllı Cihazım"): battery, range, odometer, tires, temps, trips, software, warnings | `telemetry`, `lastTripInfo`, `versionInfo`, `cpdInfo`, `dataVolume`, … (used) |
| `GET /info/api/v2/VehicleInfo?vin=` | tva-api | same telemetry, older schema (the native home widget still uses v2) | alive; Flutter moved to v3 in 2.1.28 |
| `GET /info/api/v1/data-volume?vin=` | tva-api | "Aylık Hücresel Bağlantı" / "Monthly cell connections" card | `{"datavolume": <int>}` (used; live value `0` on 26 Dec 2026; v3 VehicleInfo carried no `dataVolume` for this car) |
| `GET /info/api/v2/FriendVehicleInfo?vin=&ownerId=` | tva-api | shared digital key view (a friend's vehicle) | alive |
| `GET /info/api/v1/DriveExperience?vin=` | ? (404 on tva/nav/superapp) | "Sürüş Deneyimi" / Driving Experience (flag `IS_TVA_DRIVING_EXPERIENCE`) | strings only; host unresolved |
| `GET /parking/api/VehicleLocation?vin=` | navigation-api | "Akıllı Cihazım Nerede?" / Last Parked location (opens GO for navigation) | alive; payload shape not yet probed |
| `GET /weather/api/v1/Observation/GetCarObservation?vin=` | navigation-api | weather at the car ("Hava Durumu") | alive; removed from the app after 2.1.22 (2.1.28+ uses `GetObservationByCoordinate*`) |
| `GET /weather/api/v1/Forecast/GetMobileHourlyForecast` | navigation-api | hourly forecast card | strings |
| `POST /weather/api/v1/Alert/CreateMobileAlertLive` | navigation-api | live weather alerts registration | strings |
| `/WorkOrder` (with `VehicleChassisNo`, `LanguageCode`) | superapp? | "Servis Geçmişi" / Service History | `smartDeviceWorkOrders[]` (`approvalDate`, `completionDate`, `kilometer`, `servicePointName`, `grandTotalPrice`, `issueTypeName`, `orderItem`, …) — strings only |

## Remote control (gRPC, `tva-api.togg.cloud:9443`)

| API | App feature | Notes |
|---|---|---|
| `tr.com.togg.tva.remotecontrol.gRpcRemoteControlService/GetClimateControlStatus` | Remote A/C status ("Klima") | server streaming, request `{1: vin}` (+ trailing watch flag) |
| `…/SendClimateControlCommand` | Remote A/C start/stop | `{1: vin, 2: {1: action 1=start 0=stop, 2: target °C}}`; streamed reply PENDING→COMPLETED/FAILED; ~10-minute command spacing; auto-stop 15 min (used) |
| `…configurator.client.VehicleConsumptionService/{CalculateChargingTimes,CalculateSaving}` | charging-time / savings calculator | removed from the app after 2.1.22; alive unknown |
| `…workorders.v1.client.WorkOrdersService/{GetWorkOrder,ListWorkOrders}` | Service History (old) | removed after 2.1.10 |
| `…notifications.client.RegistrationService/*` | push registration | removed after 2.1.22 |
| `…program.events.client.{ProgramAchievementHistory,ProgramBalanceService,ProgramEventService,ProgramLeaderboardService,ProgramPointBurnService,ProgramRewardService}`, `…achievements.client.MagnetService/*` | ToggTAG/program, achievements | removed after 2.1.10–2.1.18 |
| `…wallet.digital.client.{DigitalWalletService,DigitalWalletNftService,DigitalWalletTapService,DigitalWalletTransactionService}/*` | digital wallet / NFT | present in 2.1.29 |

## Subscriptions, warranty, service

| API | Host | Trumore screen / UI label | Notes |
|---|---|---|---|
| `GET /integration/api/v2/Package/{country}/subscriptions` | superapp-api:8443 | "Dijital Premium Paket" / "Adaptif Sürüş Paketi" cards | `PackageSubscriptionDTO` (`id`, `vin`, `packageType` e.g. `DSP`, `customerId`, `status` e.g. `Free Trial`, `statusCode`, `isFreeTrial`, `imageUrl`, `startDate`, `endDate`); country code must be **`tur`** (TR/tr → 400) |
| `GET /integration/api/v1/Package/{country}/subscriptions` | superapp-api:8443 | same, older version | removed from app after 2.1.25; **alive** (401) |
| `POST /insurance/api/v1/ExtendedWarranty/SmartDevices` | superapp-api:8443 | "Garanti" (warranty) | rows per VIN with `smartDeviceWarranties` (used) |
| `POST /insurance/api/v1/ExtendedWarranty/Cancel`, `…/CancelBasket` | superapp-api:8443 | cancel extended warranty | removed after 2.1.18; **alive** (405 = POST only) |
| `GET /integration/api/v1/ServiceAppointments/…` | superapp-api:8443 | "Servis Randevusu" / "Randevu Bilgileri" (new in 2.1.29): `user-vins`, `{country}`, `{country}/advisors|cities|service-points|time-slots|work-types`, `{country}/{id}/cancel|details|reschedule` | `user-vins` returns the vehicle list; `{country}/work-types` returns the 4 service types; `{country}` list → 400 without extra query (unresolved) |
| `/integration/api/v1/Appointments/…` | superapp-api:8443 | old appointment flow, still present alongside the new one | `GET /Appointments/tur` → list; fields `uuid`, `createDate`, `appointmentType{name,shortCode}`, `timeslot{startDate,endDate}`, `servicePoint{name,address}`, `appointmentStatus`, `appointmentProduct` (car has one `Delivery`/`DONE` appointment) |
| `/vin-manage/api/v2/Vin/policyinformation`, `/vin-manage/api/v2/Vin/Request/StepComplete` | superapp? | insurance policy / VIN ownership | strings |
| `/Vin/ServiceCards/` | ? | service cards | strings |
| `GET /ota/v1/distributions/` | ? | "Yeni Yazılım Güncelleştirmesi" / OTA | strings |
| `GET /profile/userManual` | superapp? | user manual link | route, not API |

## Smart Access / digital key

All under `tva-api.togg.cloud/smart-access/api/v1` (used by the BLE flow — the
certificate is required before the car accepts BLE commands):

- `Certificates/{GetCertificate,CreateCertificate,DeleteCertificate,GetAllCertificates}`
- `UserPhoneRelation/CheckUserPhoneRelation`
- `ShareProcess/{CreateSession,sessionDetail,ReplyToSession,DeclineInvite,GetPendingInvites,GetAllSharedPubKeys}`
- `VehicleOwnerRelation/{ClaimCarToUser,DeleteVehicleOwnerRelation}` — **never** call `ClaimCarToUser` with `overwritePhoneRelation=true`: it revokes the owner's working Trumore phone key.

App screens: "Dijital Anahtar" (digital key, QR invite), share key ("Anahtarı paylaş"), pending invites. BLE GATT service `f0002412-…` / command `f0002413-…` / status `f0002415-…` — out of scope for the REST integration.

## Config, notifications, misc

| API | Notes |
|---|---|
| `GET /configs/api/v1/{Configuration,Country,Language,Region}/encrypted/all` | runtime config (2.1.28+); plain `/all` is **alive** (401) though the app stopped using it after 2.1.26 |
| `/configs/api/v1/Campaign/mobile-list`, `/configs/api/v1/Campaign/mobile/{campaignId}` | campaigns |
| `GET /integration/api/v1/Notifications/all` | notification list |
| `/integration/api/v1/Tickets/{ticketId}/{country}/attachment/{attachmentId}` | support tickets |
| `/integration/api/v1/UserProfile/…` | profile, member details, advanced data |
| `GET /integration/api/v1/Profile` | old profile endpoint; removed after 2.1.10, **alive** (401) |
| `/configs/api/v1/UserConfig`, `/configs/api/v1/Ownership` | old config endpoints; removed, **alive** (401) |
| `/navigation/settings/warning` | navigation warning settings; removed in 2.1.29 (4s→404 not probed) |
| `/poi-manager/allActivePoiTypes` | POI categories |
| `/v/v1/api/catalog/brands`, `/configuratorV2/…` | catalogue/vehicle configurator |
| `/smartDeviceSplash/smartDeviceWebView`, `/smartDeviceSplash/myDigitalSubscriptions` | in-app web views for package purchase (removed from 2.1.29 strings) |
| `/integration/api/v1/Documents` | old document hub; **gone** (404) |

## Removed and confirmed gone (404)

- `/remote-control/api/v1` (last in 2.1.10) — tva-api / navigation-api 404; the app now uses the gRPC climate service.
- `/integration/api/v1/Documents` (last in 2.1.5).
- `/v4/cars/{makes,models,engines,fuels}` (last in 2.1.22) — 404 on navigation-api; host unconfirmed.
- `/integration/api/v1/DriveExperience` (2.1.28/29) — 404 on all three probed hosts; host unresolved.

## Not car telemetry

Earn/Trumore Card (`/users/*`, `/earn/*`, `earn-checkout`, `network.blockchain`),
chatbot (`chatbot.togg.cloud`), insurance quoting (`togg.sigortayeri.com`),
payment (Paycell/Turkcell tokenization), appstore (TruStore) — omitted here.

## Live probe results (26 Dec 2026, Home Assistant `api_probe`)

- `GET /info/api/v1/data-volume?vin=` → 200 `{"datavolume": 0}`.
- `GET /info/api/v3/VehicleInfo?vin=` → 200; `dataVolume` and `cpdInfo` are `null`
  on this car; `versionInfo.version` = `2.2.0`.
- `GET /integration/api/v2/Package/tur/subscriptions` → 200, one `DSP` package,
  `status: "Free Trial"`, `isFreeTrial: true`, `2026-12-03` → `2027-02-03`
  (`TR`/`tr` → 400, `tur`/`TUR` → 200).
- `GET /integration/api/v1/Package/tur/subscriptions` → same list (v1 still live).
- `GET /integration/api/v1/Appointments/tur` → 200, one `Delivery` / `DONE`
  appointment at Çekmeköy Servis & Teslimat Merkezi (2026-12-03).
- `GET /integration/api/v1/ServiceAppointments/user-vins` → 200, the vehicle row.
- `GET /integration/api/v1/ServiceAppointments/tur/work-types` → 200, 4 types.
- `GET /integration/api/v1/ServiceAppointments/tur` → 400; with `?vin=` → 200
  empty list (no service appointments for this car).
- `GET /integration/api/v1/Notifications/all` → 200, app notification list.
- `GET /navigation-api…/weather/api/v1/Observation/GetCarObservation` → 400
  unless `latitude`+`longitude` are sent (not `vin`); with the car's live
  coordinates → 500 `NullReferenceException` (server-side, unresolved).
- `GET /navigation-api…/parking/api/VehicleLocation` → 200 `[]` with `vin`,
  `vinNumber`, `plateNumber`, `plate`, `vehicleId`, or no params.
- `GET /tva-api…/smart-access/api/v1/Certificates/GetAllCertificates` → 400
  needs `phonePublicKey` (the phone's key-store public key — not available to
  an HA integration).
- `/WorkOrder` (service history) → 404 on tva-api `/WorkOrder` and superapp
  `/integration/api/v1/WorkOrder`; the correct host/path is unresolved.
- `GET /tva-api…/info/api/v1/DriveExperience` → 404 on tva/nav/superapp hosts.

## Unverified

HTTP methods and request bodies are not in the string evidence; `alive` only
means the route answered before auth (401) or with the wrong verb (405).
Payload shapes marked "strings" come from Dart field names and demo JSON,
not from a live response.
