"""Tracker service for managing cumulative statistics."""
from app.models.domain import Tracker, Event


class TrackerService:
    """
    Service for managing game tracker (cumulative statistics).
    
    Currently only tracks total points, but designed to be easily
    extensible for additional metrics.
    """
    
    def apply_events(self, tracker: Tracker, events: list[Event]) -> Tracker:
        """
        Apply a list of events to a tracker and return updated tracker.
        
        Args:
            tracker: Current tracker state
            events: List of events to apply
            
        Returns:
            New tracker with events applied
        """
        # Create a copy to avoid mutating the original
        new_tracker = tracker.copy()
        
        for event in events:
            if event.event_type == "points_earned":
                points = event.data.get("points", 0)
                new_tracker.total_points += points
            
            elif event.event_type == "milestone_reached":
                bonus_points = event.data.get("bonus_points", 0)
                new_tracker.total_points += bonus_points
            
            # TODO: Add handling for other event types as game logic expands
            # elif event.event_type == "resource_collected":
            #     new_tracker.total_resources += event.data.get("amount", 0)
        
        return new_tracker
    
    def create_initial_tracker(self) -> Tracker:
        """
        Create a new tracker with initial values.
        
        Returns:
            Fresh tracker instance
        """
        return Tracker(total_points=0)


# Global service instance
tracker_service = TrackerService()
