# HeritageTrails Entity-Relationship Diagram

The following diagram represents the MySQL database defined in `schema.sql`.

```mermaid
erDiagram
    CITIES ||--o{ LANDMARKS : contains
    ITINERARIES ||--o{ ITINERARY_STOPS : includes
    LANDMARKS ||--o{ ITINERARY_STOPS : appears_in
    ITINERARIES ||--o{ ITINERARY_MODES : offers
    TOUR_MODES ||--o{ ITINERARY_MODES : is_available_as
    ITINERARY_MODES ||--o{ BOOKINGS : supports

    CITIES {
        int CityID PK
        varchar Name
        varchar State
        text HistoricalSignificance
        boolean IsActive
    }

    LANDMARKS {
        int LandmarkID PK
        int CityID FK
        varchar Name
        text Description
        decimal EntryFee
        boolean IsActive
    }

    ITINERARIES {
        int ItineraryID PK
        varchar Title
        decimal BasePrice
        int DurationHours
        boolean IsActive
    }

    ITINERARY_STOPS {
        int StopID PK
        int ItineraryID FK
        int LandmarkID FK
        int StopOrder
        boolean IsActive
    }

    TOUR_MODES {
        int TourModeID PK
        varchar ModeCode UK
        varchar ModeName
        enum CapacityUnit
        varchar Description
        boolean IsActive
    }

    ITINERARY_MODES {
        int ItineraryID PK,FK
        int TourModeID PK,FK
        int CapacityLimit
        boolean IsActive
    }

    BOOKINGS {
        int BookingID PK
        varchar CustomerName
        varchar CustomerEmail
        int ItineraryID FK
        int TourModeID FK
        date TravelDate
        int GroupSize
        int VehicleCount
        timestamp BookingDate
        decimal FinalPrice
        varchar PaymentStatus
        boolean IsActive
    }
```

## Relationship Summary

| Relationship | Cardinality | Key / constraint |
|---|---|---|
| A city contains landmarks | 1 to many | `Landmarks.CityID` references `Cities.CityID` |
| An itinerary includes landmarks | Many to many | Resolved by `Itinerary_Stops`; `StopOrder` defines the visit sequence |
| An itinerary offers tour modes | Many to many | Resolved by `Itinerary_Modes`; its primary key is `(ItineraryID, TourModeID)` |
| A supported itinerary/mode combination receives bookings | 1 to many | `Bookings(ItineraryID, TourModeID)` references `Itinerary_Modes(ItineraryID, TourModeID)` |

`IsActive` columns implement soft deletion. The `GetItineraryDetails` procedure, `PreventDuplicateLandmark` trigger, and `CheckCapacityConstraint` trigger are database behaviors rather than separate entities.
