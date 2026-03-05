from sqlalchemy.orm import Session
from datetime import datetime
from app.models import Order, OrderStatus, User, Rate

class ExecutionEngine:
    def evaluate_order(self, order: Order, current_rate: float) -> bool:
        """
        Check if the current rate meets the user's target rate.
        For USD to INR, we trigger when current_rate >= target_rate.
        """
        return current_rate >= order.target_rate

    def execute_order(self, db: Session, order: Order, current_rate: float) -> bool:
        """
        Processes the currency conversion if valid.
        Updates user balances and order status.
        """
        if order.status != OrderStatus.PENDING:
            return False
        
        user = db.query(User).filter(User.id == order.user_id).first()
        if not user or user.balance_usd < order.amount_usd:
            return False
        
        # Calculations
        inr_gained = order.amount_usd * current_rate
        
        # Atomic-ish updates
        user.balance_usd -= order.amount_usd
        user.balance_inr += inr_gained
        
        order.status = OrderStatus.EXECUTED
        order.executed_at = datetime.now()
        
        db.commit()
        db.refresh(order)
        db.refresh(user)
        return True

    def scan_and_execute(self, db: Session):
        """
        Checks all pending orders against the latest market rate.
        """
        last_rate_obj = db.query(Rate).order_by(Rate.timestamp.desc()).first()
        if not last_rate_obj:
            return
            
        current_rate = last_rate_obj.rate
        
        pending_orders = db.query(Order).filter(Order.status == OrderStatus.PENDING).all()
        for order in pending_orders:
            if self.evaluate_order(order, current_rate):
                self.execute_order(db, order, current_rate)
