
from crewai import Crew, Process, Task

from agents.order_catalog_agent import create_order_catalog_agent
from agents.support_escalation_agent import create_support_escalation_agent


def create_ecommerce_crew(user_id: str, customer_message: str):
    order_agent = create_order_catalog_agent()
    support_agent = create_support_escalation_agent()

    order_task = Task(
        description=(
            "Handle this ShopEase customer request.\n"
            "Customer ID: {user_id}\n"
            "Customer message: {customer_message}\n\n"

            "ORDER PROCESSING RULES:\n"
            "1. Identify the exact product ID and quantity explicitly "
            "requested by the customer.\n"
            "2. If the customer asks to add a product to the cart, "
            "use add_to_cart with only that product and quantity.\n"
            "3. If the customer asks to place or confirm an order, "
            "check the cart and identify the requested product and "
            "quantity. Call create_order with exactly these arguments: "
            "user_id, product_id and quantity.\n"
            "4. Never order all cart items automatically.\n"
            "5. Never include another product unless the customer "
            "explicitly requests it.\n"
            "6. If the requested product or quantity is unclear, "
            "ask the customer for clarification instead of placing "
            "an order.\n"
            "7. Never place an order without explicit customer "
            "confirmation.\n"
            "8. Report the actual order total returned by the tool. "
            "Do not calculate a total using unrelated cart items.\n"
            "9. Never invent product, stock, price or order details.\n\n"

            "For requests unrelated to products, carts or orders, "
            "state that no order action is required."
        ),
        expected_output=(
            "A concise report of the requested product and quantity, "
            "the cart or order action performed, and the actual order "
            "total, or a statement that no order action was required."
        ),
        agent=order_agent,
    )

    support_task = Task(
        description=(
            "You are the ShopEase Customer Support Specialist.\n"
            "Customer ID: {user_id}\n"
            "Original customer message: {customer_message}\n\n"
            "Review the previous specialist's report.\n"
            "Use tracking tools for delivery questions and policy "
            "retrieval for policy questions.\n"
            "For complaints or unresolved support issues, check "
            "for duplicate escalations before creating a ticket.\n"
            "Create a support ticket only when appropriate.\n"
            "If no support action is relevant, state that clearly.\n"
            "Do not invent policy or tracking information.\n"
            "Provide one clear, customer-friendly final response."
        ),
        expected_output=(
            "A customer-friendly response including relevant order "
            "information, policy guidance or support ticket details."
        ),
        agent=support_agent,
        context=[order_task],
    )

    return Crew(
        agents=[order_agent, support_agent],
        tasks=[order_task, support_task],
        process=Process.sequential,
        verbose=True,
    )


async def run_customer_support(user_id: str, customer_message: str):
    crew = create_ecommerce_crew(user_id, customer_message)

    result = await crew.kickoff_async(
        inputs={
            "user_id": user_id,
            "customer_message": customer_message,
        }
    )

    return str(result)
